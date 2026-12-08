"""
UrbanVerse - Secure dataset version download tests.
"""

import os
import shutil
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User
from datahub.models import Dataset, DatasetVersion


class DatasetVersionDownloadTests(TestCase):
    def setUp(self):
        self.media = tempfile.mkdtemp()
        self._override = override_settings(MEDIA_ROOT=self.media)
        self._override.enable()
        pw = self.pw = "VersionPass2026!"
        self.analyst = User.objects.create_user("ver_analyst", "ver_analyst@uv.local", pw, role=User.Role.ANALYST)
        self.viewer = User.objects.create_user("ver_viewer", "ver_viewer@uv.local", pw, role=User.Role.VIEWER)
        self.planner = User.objects.create_user("ver_planner", "ver_planner@uv.local", pw, role=User.Role.PLANNER)

        def make_dataset(title, name):
            return Dataset.objects.create(
                title=title,
                file=SimpleUploadedFile(name, b"a,b\n1,2\n", content_type="text/csv"),
                original_filename=name,
                file_type=Dataset.FileType.CSV,
                uploaded_by=self.analyst,
            )

        self.dataset = make_dataset("Traffic", "traffic.csv")
        self.other_dataset = make_dataset("Water", "water.csv")
        self.version = DatasetVersion.objects.create(
            dataset=self.dataset,
            version_number=1,
            version_type=DatasetVersion.VersionType.CLEANED,
            file=SimpleUploadedFile("traffic_clean.csv", b"a,b\n1,2\n", content_type="text/csv"),
            created_by=self.analyst,
        )

    def tearDown(self):
        self._override.disable()
        shutil.rmtree(self.media, ignore_errors=True)

    def login(self, user):
        self.client.login(username=user.username, password=self.pw)

    def _url(self, dataset=None, version=None):
        return reverse(
            "datahub:dataset_version_download",
            args=[(dataset or self.dataset).pk, (version or self.version).pk],
        )

    def test_analyst_downloads_version_as_attachment(self):
        self.login(self.analyst)
        resp = self.client.get(self._url())
        self.assertEqual(resp.status_code, 200)
        self.assertIn("attachment", resp["Content-Disposition"])
        self.assertEqual(b"".join(resp.streaming_content), b"a,b\n1,2\n")

    def test_viewer_and_planner_forbidden(self):
        for user in (self.viewer, self.planner):
            self.client.logout()
            self.login(user)
            self.assertEqual(self.client.get(self._url()).status_code, 403)

    def test_anonymous_redirected_to_login(self):
        resp = self.client.get(self._url())
        self.assertEqual(resp.status_code, 302)
        self.assertIn("login", resp["Location"])

    def test_version_must_belong_to_dataset(self):
        self.login(self.analyst)
        self.assertEqual(self.client.get(self._url(dataset=self.other_dataset)).status_code, 404)

    def test_missing_file_on_disk_is_404(self):
        os.remove(self.version.file.path)
        self.login(self.analyst)
        self.assertEqual(self.client.get(self._url()).status_code, 404)

    def test_detail_page_uses_protected_url_not_media_link(self):
        self.login(self.analyst)
        resp = self.client.get(reverse("datahub:dataset_detail", args=[self.dataset.pk]))
        self.assertContains(resp, self._url())
        self.assertNotContains(resp, self.version.file.url)


class DatasetMetadataEditTests(TestCase):
    def setUp(self):
        self.media = tempfile.mkdtemp()
        self._override = override_settings(MEDIA_ROOT=self.media)
        self._override.enable()
        self.pw = "EditPass2026!"
        self.analyst = User.objects.create_user("ed_analyst", "ed_analyst@uv.local", self.pw, role=User.Role.ANALYST)
        self.viewer = User.objects.create_user("ed_viewer", "ed_viewer@uv.local", self.pw, role=User.Role.VIEWER)
        self.dataset = Dataset.objects.create(
            title="Old Title",
            file=SimpleUploadedFile("o.csv", b"a,b\n1,2\n", content_type="text/csv"),
            original_filename="o.csv", file_type=Dataset.FileType.CSV, uploaded_by=self.analyst,
        )
        self.url = reverse("datahub:dataset_edit", args=[self.dataset.pk])

    def tearDown(self):
        self._override.disable()
        shutil.rmtree(self.media, ignore_errors=True)

    def test_analyst_updates_metadata_file_untouched(self):
        self.client.login(username="ed_analyst", password=self.pw)
        self.assertEqual(self.client.get(self.url).status_code, 200)
        original_file = self.dataset.file.name
        resp = self.client.post(self.url, {
            "title": "New Title", "category": self.dataset.category, "city": "",
            "data_source": "Sensor grid", "description": "Updated", "is_public": "on",
        })
        self.assertRedirects(resp, reverse("datahub:dataset_detail", args=[self.dataset.pk]))
        self.dataset.refresh_from_db()
        self.assertEqual(self.dataset.title, "New Title")
        self.assertTrue(self.dataset.is_public)
        self.assertEqual(self.dataset.file.name, original_file)

    def test_blank_title_rejected(self):
        self.client.login(username="ed_analyst", password=self.pw)
        resp = self.client.post(self.url, {"title": "", "category": self.dataset.category})
        self.assertEqual(resp.status_code, 200)
        self.dataset.refresh_from_db()
        self.assertEqual(self.dataset.title, "Old Title")

    def test_viewer_forbidden(self):
        self.client.login(username="ed_viewer", password=self.pw)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertEqual(self.client.post(self.url, {"title": "Hax"}).status_code, 403)

    def test_edit_button_on_detail_page(self):
        self.client.login(username="ed_analyst", password=self.pw)
        self.assertContains(self.client.get(reverse("datahub:dataset_detail", args=[self.dataset.pk])), self.url)
