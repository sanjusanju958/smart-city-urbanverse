"""
UrbanVerse - Data Hub Automated Test Suite
Phase 6: Dataset Ingestion, Quality Validation, Non-Destructive Cleaning, and Versioning Tests.
"""

import io
import os
import shutil
import tempfile
import pandas as pd
from decimal import Decimal
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from core.models import City, AuditLog
from datahub.models import Dataset, DatasetVersion, DataValidationReport
from datahub.services import (
    validate_dataset_file,
    generate_safe_filename,
    process_dataset_ingestion,
    run_data_validation,
    clean_dataset_and_create_version,
)


class DataHubTests(TestCase):
    """
    Unit and integration tests for Data Hub models, services, and views.
    """

    def setUp(self):
        self.temp_media = tempfile.mkdtemp()
        self.password = "AnalystSecurePass2026!"

        self.analyst = User.objects.create_user(
            username="test_analyst",
            email="analyst@urbanverse.local",
            password=self.password,
            role=User.Role.ANALYST,
        )
        self.planner = User.objects.create_user(
            username="test_planner",
            email="planner@urbanverse.local",
            password=self.password,
            role=User.Role.PLANNER,
        )
        self.viewer = User.objects.create_user(
            username="test_viewer",
            email="viewer@urbanverse.local",
            password=self.password,
            role=User.Role.VIEWER,
        )

        self.city = City.objects.create(
            name="Indore Clean City",
            state="Madhya Pradesh",
            country="India",
            population=3200000,
            geographic_area=Decimal("276.00"),
        )

        # Sample CSV data
        self.csv_content = (
            "timestamp,traffic_volume,average_speed,zone\n"
            "2026-01-01 08:00,1200,45,Zone A\n"
            "2026-01-01 09:00,1800,28,Zone A\n"
            "2026-01-01 10:00,1500,35,Zone B\n"
            "2026-01-01 10:00,1500,35,Zone B\n"  # Duplicate row
            "2026-01-01 11:00,,22,Zone C\n"     # Missing volume
        ).encode("utf-8")

        self.uploaded_file = SimpleUploadedFile(
            "indore_traffic.csv",
            self.csv_content,
            content_type="text/csv",
        )

    def tearDown(self):
        shutil.rmtree(self.temp_media, ignore_errors=True)

    def test_safe_filename_generation_prevents_path_traversal(self):
        malicious_name = "../../../etc/passwd.csv"
        safe_name = generate_safe_filename(malicious_name)
        self.assertNotIn("..", safe_name)
        self.assertNotIn("/", safe_name)
        self.assertNotIn("\\", safe_name)
        self.assertTrue(safe_name.endswith(".csv"))

    def test_file_validation_rejects_disallowed_extensions(self):
        bad_file = SimpleUploadedFile(
            "malware.exe",
            b"MZ\x90\x00\x03\x00\x00\x00",
            content_type="application/x-msdownload",
        )
        with self.assertRaises(ValidationError):
            validate_dataset_file(bad_file)

    def test_file_validation_rejects_oversized_files(self):
        oversized_file = SimpleUploadedFile(
            "huge_data.csv",
            b"x" * 100,
            content_type="text/csv",
        )
        oversized_file.size = 30 * 1024 * 1024  # 30 MB
        with self.assertRaises(ValidationError):
            validate_dataset_file(oversized_file)

    def test_file_validation_accepts_valid_csv(self):
        file_type = validate_dataset_file(self.uploaded_file)
        self.assertEqual(file_type, "CSV")

    def test_dataset_upload_and_schema_profiling(self):
        self.client.login(username="test_analyst", password=self.password)
        upload_url = reverse("datahub:dataset_upload")

        response = self.client.post(
            upload_url,
            {
                "title": "Indore Transit Telemetry",
                "category": Dataset.Category.TRANSPORTATION,
                "city": self.city.pk,
                "data_source": "Municipal Smart Bus GPS",
                "description": "Peak hour bus corridor speeds.",
                "file": self.uploaded_file,
                "is_public": True,
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)

        dataset = Dataset.objects.get(title="Indore Transit Telemetry")
        self.assertEqual(dataset.file_type, "CSV")
        self.assertEqual(dataset.row_count, 5)
        self.assertEqual(dataset.column_count, 4)
        self.assertEqual(dataset.status, Dataset.Status.PROCESSED)
        self.assertIn("traffic_volume", dataset.columns_schema)

    def test_validation_engine_computes_quality_score(self):
        dataset = Dataset.objects.create(
            title="Raw Traffic Ingestion",
            category=Dataset.Category.TRANSPORTATION,
            city=self.city,
            data_source="IoT Sensors",
            file=self.uploaded_file,
            file_type="CSV",
            uploaded_by=self.analyst,
        )
        process_dataset_ingestion(dataset)

        report = run_data_validation(dataset, self.analyst)
        self.assertEqual(report.total_records, 5)
        self.assertEqual(report.duplicate_rows_count, 1)
        self.assertGreaterEqual(report.missing_values_count, 1)
        self.assertLess(report.quality_score, Decimal("100.00"))
        self.assertEqual(dataset.status, Dataset.Status.VALIDATED)

    def test_non_destructive_cleaning_preserves_raw_file(self):
        dataset = Dataset.objects.create(
            title="Indore Traffic To Clean",
            category=Dataset.Category.TRANSPORTATION,
            city=self.city,
            data_source="Loop Detectors",
            file=self.uploaded_file,
            file_type="CSV",
            uploaded_by=self.analyst,
        )
        process_dataset_ingestion(dataset)

        original_file_path = dataset.file.path
        with open(original_file_path, "rb") as f:
            original_bytes = f.read()

        version = clean_dataset_and_create_version(
            dataset=dataset,
            user=self.analyst,
            drop_duplicates=True,
            missing_strategy="drop",
        )

        # Original file is preserved unchanged
        with open(original_file_path, "rb") as f:
            self.assertEqual(f.read(), original_bytes)

        # New version file created and row count reduced from 5 to 3
        self.assertTrue(os.path.exists(version.file.path))
        self.assertNotEqual(version.file.path, original_file_path)
        self.assertEqual(version.row_count, 3)
        self.assertEqual(dataset.status, Dataset.Status.CLEANED)
        self.assertEqual(dataset.versions.count(), 1)

    def test_dataset_preview_limits_records_to_prevent_memory_overload(self):
        # Create dataset with 60 rows
        large_data = "id,val\n" + "\n".join([f"{i},{i*10}" for i in range(1, 65)])
        large_file = SimpleUploadedFile("large_test.csv", large_data.encode("utf-8"), content_type="text/csv")

        dataset = Dataset.objects.create(
            title="Preview Cap Dataset",
            category=Dataset.Category.ENERGY,
            city=self.city,
            data_source="Grid Meters",
            file=large_file,
            file_type="CSV",
            uploaded_by=self.analyst,
        )
        process_dataset_ingestion(dataset)

        self.client.login(username="test_analyst", password=self.password)
        detail_url = reverse("datahub:dataset_detail", kwargs={"pk": dataset.pk})
        response = self.client.get(detail_url)
        self.assertEqual(response.status_code, 200)

        # Preview rows in context should be capped at 50
        preview_rows = response.context["preview_rows"]
        self.assertEqual(len(preview_rows), 50)

    def test_role_authorization_planner_cannot_upload_dataset(self):
        self.client.login(username="test_planner", password=self.password)
        upload_url = reverse("datahub:dataset_upload")
        response = self.client.get(upload_url)
        self.assertEqual(response.status_code, 403)

    def test_role_authorization_viewer_cannot_delete_dataset(self):
        dataset = Dataset.objects.create(
            title="Delete Test Dataset",
            category=Dataset.Category.WASTE,
            file=self.uploaded_file,
            uploaded_by=self.analyst,
        )
        self.client.login(username="test_viewer", password=self.password)
        del_url = reverse("datahub:dataset_delete", kwargs={"pk": dataset.pk})
        response = self.client.post(del_url)
        self.assertEqual(response.status_code, 403)
