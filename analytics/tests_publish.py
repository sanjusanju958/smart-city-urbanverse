"""
UrbanVerse - Analytics publication controls (runs and AI insights).
"""

import shutil
import tempfile
from decimal import Decimal

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User
from core.models import City, AuditLog
from datahub.models import Dataset
from analytics.models import AnalyticsModelRun, DataInsight


class PublicationToggleTests(TestCase):
    def setUp(self):
        self.media = tempfile.mkdtemp()
        self._override = override_settings(MEDIA_ROOT=self.media)
        self._override.enable()
        pw = self.pw = "TogglePass2026!"
        self.analyst = User.objects.create_user("tg_analyst", "tg_analyst@uv.local", pw, role=User.Role.ANALYST)
        self.planner = User.objects.create_user("tg_planner", "tg_planner@uv.local", pw, role=User.Role.PLANNER)
        self.viewer = User.objects.create_user("tg_viewer", "tg_viewer@uv.local", pw, role=User.Role.VIEWER)
        self.city = City.objects.create(
            name="Toggle City", state="Kerala", country="India",
            population=700000, geographic_area=Decimal("80.00"),
        )
        self.dataset = Dataset.objects.create(
            title="Toggle Dataset",
            file=SimpleUploadedFile("t.csv", b"a,b\n1,2\n", content_type="text/csv"),
            original_filename="t.csv",
            file_type=Dataset.FileType.CSV,
            uploaded_by=self.analyst,
        )
        self.run = AnalyticsModelRun.objects.create(
            title="Congestion Study", domain=AnalyticsModelRun.Domain.TRANSPORTATION,
            dataset=self.dataset, city=self.city, executed_by=self.analyst, is_published=False,
        )
        self.insight = DataInsight.objects.create(
            dataset=self.dataset, title="Peak hour anomaly", description="Traffic spikes at 9am.",
            created_by=self.analyst, is_published=False,
        )

    def tearDown(self):
        self._override.disable()
        shutil.rmtree(self.media, ignore_errors=True)

    def login(self, user):
        self.client.login(username=user.username, password=self.pw)

    # ---- runs ----
    def test_run_publish_then_withdraw_reflected_on_viewer_portal(self):
        viewer_url = reverse("analytics:viewer_analytics")
        self.login(self.viewer)
        self.assertNotContains(self.client.get(viewer_url), "Congestion Study")
        self.client.logout()

        self.login(self.analyst)
        resp = self.client.post(reverse("analytics:toggle_run_publish", args=[self.run.pk]))
        self.assertRedirects(resp, reverse("analytics:urban_analytics"), fetch_redirect_response=False)
        self.run.refresh_from_db()
        self.assertTrue(self.run.is_published)
        self.assertTrue(AuditLog.objects.filter(module="ANALYTICS", description__icontains="Congestion Study").exists())
        self.client.logout()

        self.login(self.viewer)
        self.assertContains(self.client.get(viewer_url), "Congestion Study")
        self.client.logout()

        self.login(self.analyst)
        self.client.post(reverse("analytics:toggle_run_publish", args=[self.run.pk]))
        self.run.refresh_from_db()
        self.assertFalse(self.run.is_published)

    # ---- insights ----
    def test_insight_publish_reflected_on_viewer_recommendations(self):
        url = reverse("ai_engine:viewer_recommendations")
        self.login(self.viewer)
        self.assertNotContains(self.client.get(url), "Peak hour anomaly")
        self.client.logout()

        self.login(self.analyst)
        self.client.post(reverse("analytics:toggle_insight_publish", args=[self.insight.pk]))
        self.insight.refresh_from_db()
        self.assertTrue(self.insight.is_published)
        self.client.logout()

        self.login(self.viewer)
        self.assertContains(self.client.get(url), "Peak hour anomaly")

    # ---- permissions / method ----
    def test_non_analysts_forbidden(self):
        for user in (self.viewer, self.planner):
            self.client.logout()
            self.login(user)
            self.assertEqual(self.client.post(reverse("analytics:toggle_run_publish", args=[self.run.pk])).status_code, 403)
            self.assertEqual(self.client.post(reverse("analytics:toggle_insight_publish", args=[self.insight.pk])).status_code, 403)
        self.run.refresh_from_db()
        self.insight.refresh_from_db()
        self.assertFalse(self.run.is_published)
        self.assertFalse(self.insight.is_published)

    def test_get_not_allowed(self):
        self.login(self.analyst)
        self.assertEqual(self.client.get(reverse("analytics:toggle_run_publish", args=[self.run.pk])).status_code, 405)
        self.assertEqual(self.client.get(reverse("analytics:toggle_insight_publish", args=[self.insight.pk])).status_code, 405)

    def test_unknown_ids_404(self):
        self.login(self.analyst)
        self.assertEqual(self.client.post(reverse("analytics:toggle_run_publish", args=[9999])).status_code, 404)
        self.assertEqual(self.client.post(reverse("analytics:toggle_insight_publish", args=[9999])).status_code, 404)

    # ---- redirect safety ----
    def test_next_param_honours_same_host_only(self):
        self.login(self.analyst)
        url = reverse("analytics:toggle_run_publish", args=[self.run.pk])
        good = self.client.post(url, {"next": "/analytics/visualization/"})
        self.assertEqual(good["Location"], "/analytics/visualization/")
        evil = self.client.post(url, {"next": "https://evil.example.com/phish"})
        self.assertEqual(evil["Location"], reverse("analytics:urban_analytics"))
        evil2 = self.client.post(url, {"next": "//evil.example.com"})
        self.assertEqual(evil2["Location"], reverse("analytics:urban_analytics"))

    def test_buttons_rendered_in_analyst_pages(self):
        self.login(self.analyst)
        self.assertContains(self.client.get(reverse("analytics:urban_analytics")),
                            reverse("analytics:toggle_run_publish", args=[self.run.pk]))
        self.assertContains(self.client.get(reverse("ai_engine:analyst_ai_insights"), {"dataset_id": self.dataset.pk}),
                            reverse("analytics:toggle_insight_publish", args=[self.insight.pk]))
