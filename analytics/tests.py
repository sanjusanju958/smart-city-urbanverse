"""
UrbanVerse - Analytics Automated Test Suite
Phase 6: Multi-Domain Urban Analytics Engine, Interactive Visualizations, and AI Data Insights Tests.
"""

from decimal import Decimal
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from core.models import City
from datahub.models import Dataset
from datahub.services import process_dataset_ingestion
from analytics.models import AnalyticsModelRun, DataInsight
from analytics.services import UrbanAnalyticsEngine, AIDataInsightsEngine


class UrbanAnalyticsTests(TestCase):
    """
    Tests for Urban Analytics mathematical engines and visualization modules.
    """

    def setUp(self):
        self.password = "AnalystSecret123!"
        self.analyst = User.objects.create_user(
            username="analytics_user",
            email="analytics@urbanverse.local",
            password=self.password,
            role=User.Role.ANALYST,
        )
        self.viewer = User.objects.create_user(
            username="viewer_user",
            email="viewer@urbanverse.local",
            password=self.password,
            role=User.Role.VIEWER,
        )

        self.city = City.objects.create(
            name="Ahmedabad Smart City",
            state="Gujarat",
            country="India",
            population=8400000,
            geographic_area=Decimal("464.16"),
        )

        # Environmental AQI CSV
        self.env_csv = SimpleUploadedFile(
            "env_data.csv",
            (
                "timestamp,pm2_5,pm10,co2,aqi\n"
                "2026-01-01,45.2,85.0,410,95\n"
                "2026-01-02,52.8,92.5,420,110\n"
                "2026-01-03,60.1,105.0,435,130\n"
                "2026-01-04,38.4,70.2,398,82\n"
            ).encode("utf-8"),
            content_type="text/csv",
        )

        self.dataset = Dataset.objects.create(
            title="Ahmedabad Air Quality Index",
            category=Dataset.Category.ENVIRONMENT,
            city=self.city,
            data_source="Municipal Sensor Grid",
            file=self.env_csv,
            file_type="CSV",
            uploaded_by=self.analyst,
        )
        process_dataset_ingestion(self.dataset)

    def test_environment_domain_analytics_computations(self):
        res = UrbanAnalyticsEngine.run_environmental_analytics(self.dataset)
        self.assertIn("metrics", res)
        self.assertIn("average_reading", res["metrics"])
        self.assertIn("chart_data", res)
        self.assertEqual(res["chart_data"]["type"], "line")
        self.assertEqual(len(res["chart_data"]["labels"]), 4)

    def test_transportation_domain_analytics_computations(self):
        traffic_file = SimpleUploadedFile(
            "traffic.csv",
            (
                "hour,volume,speed\n"
                "08:00,1400,32\n"
                "09:00,2100,22\n"
                "10:00,1850,26\n"
            ).encode("utf-8"),
            content_type="text/csv",
        )
        traffic_ds = Dataset.objects.create(
            title="Corridor Traffic",
            category=Dataset.Category.TRANSPORTATION,
            city=self.city,
            file=traffic_file,
            uploaded_by=self.analyst,
        )
        process_dataset_ingestion(traffic_ds)

        res = UrbanAnalyticsEngine.run_transportation_analytics(traffic_ds)
        self.assertIn("total_flow", res["metrics"])
        self.assertIn("average_speed_kmh", res["metrics"])
        self.assertIn("congestion_index_pct", res["metrics"])
        self.assertEqual(res["chart_data"]["type"], "bar")

    def test_missing_column_graceful_handling(self):
        # Dataset without expected numerical columns
        empty_cols_file = SimpleUploadedFile(
            "dummy.csv",
            "name,status\nstation1,active\nstation2,inactive\n".encode("utf-8"),
            content_type="text/csv",
        )
        dummy_ds = Dataset.objects.create(
            title="Station Metadata",
            category=Dataset.Category.ENERGY,
            city=self.city,
            file=empty_cols_file,
            uploaded_by=self.analyst,
        )
        process_dataset_ingestion(dummy_ds)

        # Engine raises ValidationError on schema incompatibility
        with self.assertRaises(ValidationError):
            UrbanAnalyticsEngine.run_energy_analytics(dummy_ds)

    def test_ai_data_insights_engine_generates_insights(self):
        insights = AIDataInsightsEngine.generate_insights_for_dataset(self.dataset, self.analyst)
        self.assertGreaterEqual(len(insights), 1)

        # Check that insights exist in the database
        db_insights = DataInsight.objects.filter(dataset=self.dataset)
        self.assertEqual(db_insights.count(), len(insights))
        for ins in db_insights:
            self.assertIn(ins.insight_type, [c[0] for c in DataInsight.InsightType.choices])

    def test_urban_analytics_view_execution_and_model_run_persistence(self):
        self.client.login(username="analytics_user", password=self.password)
        analytics_url = reverse("analytics:urban_analytics")

        response = self.client.post(
            f"{analytics_url}?dataset_id={self.dataset.pk}&domain=ENVIRONMENT",
            {
                "action": "save_run",
                "run_title": "Air Quality Assessment Run #1",
                "is_published": "on",
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)

        run = AnalyticsModelRun.objects.get(title="Air Quality Assessment Run #1")
        self.assertEqual(run.domain, AnalyticsModelRun.Domain.ENVIRONMENT)
        self.assertTrue(run.is_published)
        self.assertIn("average_reading", run.results_summary)

    def test_visualization_view_generates_valid_chart_json(self):
        self.client.login(username="analytics_user", password=self.password)
        vis_url = reverse("analytics:visualization")

        response = self.client.get(
            vis_url,
            {
                "dataset_id": self.dataset.pk,
                "x_col": "timestamp",
                "y_col": "aqi",
                "chart_type": "bar",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("chart_data", response.context)
        self.assertEqual(response.context["chart_type"], "bar")
        self.assertEqual(len(response.context["chart_data"]["labels"]), 4)

    def test_public_viewer_analytics_portal_isolates_published_records(self):
        published_run = AnalyticsModelRun.objects.create(
            title="Published Public Indicator",
            domain=AnalyticsModelRun.Domain.ENVIRONMENT,
            dataset=self.dataset,
            city=self.city,
            executed_by=self.analyst,
            is_published=True,
            results_summary={"average_aqi": 104.2},
        )
        unpublished_run = AnalyticsModelRun.objects.create(
            title="Internal Confidential Calibration",
            domain=AnalyticsModelRun.Domain.ENVIRONMENT,
            dataset=self.dataset,
            city=self.city,
            executed_by=self.analyst,
            is_published=False,
            results_summary={"average_aqi": 99.1},
        )

        self.client.login(username="viewer_user", password=self.password)
        viewer_url = reverse("analytics:viewer_analytics")
        response = self.client.get(viewer_url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Published Public Indicator")
        self.assertNotContains(response, "Internal Confidential Calibration")

    def test_viewer_cannot_access_analyst_workbench(self):
        self.client.login(username="viewer_user", password=self.password)
        analyst_url = reverse("analytics:urban_analytics")
        response = self.client.get(analyst_url)
        self.assertEqual(response.status_code, 403)
