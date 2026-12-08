"""
UrbanVerse - Report publishing workflow tests (admin/analyst publish, viewers read).
"""

import shutil
import tempfile
from decimal import Decimal

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User
from core.models import City, AuditLog
from reports.models import PublishedReport


class PublishedReportWorkflowTests(TestCase):
    def setUp(self):
        self.media = tempfile.mkdtemp()
        self._override = override_settings(MEDIA_ROOT=self.media)
        self._override.enable()
        pw = self.pw = "PublishPass2026!"
        self.admin = User.objects.create_user("pub_admin", "pub_admin@uv.local", pw, role=User.Role.ADMIN)
        self.analyst = User.objects.create_user("pub_analyst", "pub_analyst@uv.local", pw, role=User.Role.ANALYST)
        self.analyst2 = User.objects.create_user("pub_analyst2", "pub_analyst2@uv.local", pw, role=User.Role.ANALYST)
        self.planner = User.objects.create_user("pub_planner", "pub_planner@uv.local", pw, role=User.Role.PLANNER)
        self.viewer = User.objects.create_user("pub_viewer", "pub_viewer@uv.local", pw, role=User.Role.VIEWER)
        self.city = City.objects.create(
            name="Report City", state="Gujarat", country="India",
            population=500000, geographic_area=Decimal("90.00"),
        )

    def tearDown(self):
        self._override.disable()
        shutil.rmtree(self.media, ignore_errors=True)

    def login(self, user):
        self.client.login(username=user.username, password=self.pw)

    def _payload(self, **extra):
        data = {
            "title": "Annual Carbon Report",
            "report_category": PublishedReport.ReportCategory.SUSTAINABILITY,
            "city": self.city.pk,
            "summary": "Emissions fell 8%.",
            "is_public": "on",
        }
        data.update(extra)
        return data

    def _report(self, owner=None, public=True, file=None):
        return PublishedReport.objects.create(
            title="Existing Report",
            report_category=PublishedReport.ReportCategory.CITY_DEVELOPMENT,
            summary="Summary",
            is_public=public,
            published_by=owner or self.analyst,
            file=file,
        )

    # ---- publish ----
    def test_analyst_publishes_report_with_pdf(self):
        self.login(self.analyst)
        pdf = SimpleUploadedFile("carbon.pdf", b"%PDF-1.4 test", content_type="application/pdf")
        resp = self.client.post(reverse("reports:published_report_create"), self._payload(file=pdf))
        self.assertRedirects(resp, reverse("reports:published_reports_manage"))
        report = PublishedReport.objects.get(title="Annual Carbon Report")
        self.assertEqual(report.published_by, self.analyst)
        self.assertTrue(report.is_public)
        self.assertTrue(report.file.name.endswith(".pdf"))
        self.assertTrue(AuditLog.objects.filter(action_type=AuditLog.ActionType.REPORT_PUBLISH).exists())

    def test_admin_can_publish(self):
        self.login(self.admin)
        self.client.post(reverse("reports:published_report_create"), self._payload())
        self.assertTrue(PublishedReport.objects.filter(title="Annual Carbon Report").exists())

    def test_disallowed_file_type_rejected(self):
        self.login(self.analyst)
        exe = SimpleUploadedFile("evil.exe", b"MZ\x90\x00", content_type="application/x-msdownload")
        resp = self.client.post(reverse("reports:published_report_create"), self._payload(file=exe))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Unsupported file type")
        self.assertFalse(PublishedReport.objects.exists())

    def test_oversize_file_rejected(self):
        from reports import forms as report_forms
        original = report_forms.MAX_REPORT_FILE_BYTES
        report_forms.MAX_REPORT_FILE_BYTES = 10
        try:
            self.login(self.analyst)
            big = SimpleUploadedFile("big.pdf", b"x" * 50, content_type="application/pdf")
            resp = self.client.post(reverse("reports:published_report_create"), self._payload(file=big))
            self.assertContains(resp, "size limit")
            self.assertFalse(PublishedReport.objects.exists())
        finally:
            report_forms.MAX_REPORT_FILE_BYTES = original

    def test_missing_required_fields_rejected(self):
        self.login(self.analyst)
        resp = self.client.post(reverse("reports:published_report_create"), {"title": ""})
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(PublishedReport.objects.exists())

    def test_planner_and_viewer_cannot_publish(self):
        for user in (self.planner, self.viewer):
            self.client.logout()
            self.login(user)
            self.assertEqual(self.client.get(reverse("reports:published_report_create")).status_code, 403)
            self.assertEqual(self.client.post(reverse("reports:published_report_create"), self._payload()).status_code, 403)
        self.assertFalse(PublishedReport.objects.exists())

    def test_anonymous_redirected_to_login(self):
        resp = self.client.get(reverse("reports:published_report_create"))
        self.assertEqual(resp.status_code, 302)
        self.assertIn("login", resp["Location"])

    # ---- visibility to citizens ----
    def test_public_report_visible_then_hidden_after_unpublish(self):
        report = self._report()
        self.login(self.viewer)
        self.assertContains(self.client.get(reverse("reports:viewer_reports")), "Existing Report")
        self.client.logout()

        self.login(self.analyst)
        self.client.post(reverse("reports:published_report_toggle", args=[report.pk]))
        report.refresh_from_db()
        self.assertFalse(report.is_public)
        self.client.logout()

        self.login(self.viewer)
        self.assertNotContains(self.client.get(reverse("reports:viewer_reports")), "Existing Report")

        # ...and can be made public again
        self.client.logout()
        self.login(self.analyst)
        self.client.post(reverse("reports:published_report_toggle", args=[report.pk]))
        report.refresh_from_db()
        self.assertTrue(report.is_public)

    # ---- ownership rules ----
    def test_analyst_cannot_toggle_or_delete_other_analysts_report(self):
        report = self._report(owner=self.analyst)
        self.login(self.analyst2)
        self.assertEqual(self.client.post(reverse("reports:published_report_toggle", args=[report.pk])).status_code, 403)
        self.assertEqual(self.client.post(reverse("reports:published_report_delete", args=[report.pk])).status_code, 403)
        report.refresh_from_db()
        self.assertTrue(report.is_public)

    def test_admin_can_manage_any_report(self):
        report = self._report(owner=self.analyst)
        self.login(self.admin)
        self.client.post(reverse("reports:published_report_toggle", args=[report.pk]))
        report.refresh_from_db()
        self.assertFalse(report.is_public)
        self.client.post(reverse("reports:published_report_delete", args=[report.pk]))
        self.assertFalse(PublishedReport.objects.filter(pk=report.pk).exists())

    def test_manage_list_scoped_per_role(self):
        self._report(owner=self.analyst)
        PublishedReport.objects.create(
            title="Analyst Two Report", report_category=PublishedReport.ReportCategory.URBAN_ANALYTICS,
            summary="s", published_by=self.analyst2,
        )
        self.login(self.analyst)
        body = self.client.get(reverse("reports:published_reports_manage")).content.decode()
        self.assertIn("Existing Report", body)
        self.assertNotIn("Analyst Two Report", body)
        self.client.logout()
        self.login(self.admin)
        body = self.client.get(reverse("reports:published_reports_manage")).content.decode()
        self.assertIn("Existing Report", body)
        self.assertIn("Analyst Two Report", body)

    def test_manage_list_filters(self):
        self._report(owner=self.analyst, public=True)
        PublishedReport.objects.create(
            title="Private Draft", report_category=PublishedReport.ReportCategory.URBAN_ANALYTICS,
            summary="s", published_by=self.analyst, is_public=False,
        )
        self.login(self.analyst)
        url = reverse("reports:published_reports_manage")
        pub = self.client.get(url, {"visibility": "public"}).content.decode()
        self.assertIn("Existing Report", pub)
        self.assertNotIn("Private Draft", pub)
        priv = self.client.get(url, {"visibility": "private"}).content.decode()
        self.assertIn("Private Draft", priv)
        self.assertNotIn("Existing Report", priv)

    def test_mutating_endpoints_reject_get(self):
        report = self._report()
        self.login(self.analyst)
        self.assertEqual(self.client.get(reverse("reports:published_report_toggle", args=[report.pk])).status_code, 405)
        self.assertEqual(self.client.get(reverse("reports:published_report_delete", args=[report.pk])).status_code, 405)

    # ---- delete & download ----
    def test_delete_removes_record_and_file(self):
        self.login(self.analyst)
        pdf = SimpleUploadedFile("gone.pdf", b"%PDF-1.4", content_type="application/pdf")
        self.client.post(reverse("reports:published_report_create"), self._payload(title="To Delete", file=pdf))
        report = PublishedReport.objects.get(title="To Delete")
        path = report.file.path
        import os
        self.assertTrue(os.path.exists(path))
        self.client.post(reverse("reports:published_report_delete", args=[report.pk]))
        self.assertFalse(PublishedReport.objects.filter(pk=report.pk).exists())
        self.assertFalse(os.path.exists(path))

    def test_staff_can_download_private_report_but_viewers_cannot(self):
        self.login(self.analyst)
        pdf = SimpleUploadedFile("secret.pdf", b"%PDF-1.4 secret", content_type="application/pdf")
        self.client.post(reverse("reports:published_report_create"), self._payload(title="Secret", file=pdf))
        report = PublishedReport.objects.get(title="Secret")
        self.client.post(reverse("reports:published_report_toggle", args=[report.pk]))  # make private
        resp = self.client.get(reverse("reports:published_report_download", args=[report.pk]))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(b"".join(resp.streaming_content), b"%PDF-1.4 secret")
        self.client.logout()

        self.login(self.viewer)
        self.assertEqual(self.client.get(reverse("reports:published_report_download", args=[report.pk])).status_code, 403)
        self.assertEqual(self.client.get(reverse("reports:viewer_report_download", args=[report.pk])).status_code, 404)

    def test_download_without_file_is_400(self):
        report = self._report()
        self.login(self.analyst)
        self.assertEqual(self.client.get(reverse("reports:published_report_download", args=[report.pk])).status_code, 400)

    def test_entry_points_present_on_report_dashboards(self):
        manage = reverse("reports:published_reports_manage")
        self.login(self.analyst)
        self.assertContains(self.client.get(reverse("reports:analyst_reports")), manage)
        self.client.logout()
        self.login(self.admin)
        self.assertContains(self.client.get(reverse("reports:admin_reports")), manage)
