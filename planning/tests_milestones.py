"""UrbanVerse - Milestone edit/delete tests."""

from decimal import Decimal
from datetime import date

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from core.models import City, Department
from planning.models import Project, ProjectMilestone


class MilestoneEditDeleteTests(TestCase):
    def setUp(self):
        pw = self.pw = "MilestonePass2026!"
        self.admin = User.objects.create_user("ms_admin", "ms_admin@uv.local", pw, role=User.Role.ADMIN)
        self.owner = User.objects.create_user("ms_owner", "ms_owner@uv.local", pw, role=User.Role.PLANNER)
        self.stranger = User.objects.create_user("ms_stranger", "ms_stranger@uv.local", pw, role=User.Role.PLANNER)
        self.viewer = User.objects.create_user("ms_viewer", "ms_viewer@uv.local", pw, role=User.Role.VIEWER)
        city = City.objects.create(name="Milestone City", state="Goa", country="India",
                                   population=100000, geographic_area=Decimal("10.00"))
        dept = Department.objects.create(name="Works", code="WRK", city=city)
        self.project = Project.objects.create(
            title="Bridge", city=city, department=dept, category=Project.Category.TRANSPORTATION,
            priority=Project.Priority.HIGH, budget=Decimal("1000000"),
            status=Project.Status.IN_PROGRESS, created_by=self.owner, lead_planner=self.owner,
        )
        self.ms = ProjectMilestone.objects.create(project=self.project, title="Foundation", order=1)

    def login(self, user):
        self.client.login(username=user.username, password=self.pw)

    def _edit_url(self):
        return reverse("planning:milestone_edit", args=[self.project.pk, self.ms.pk])

    def _delete_url(self):
        return reverse("planning:milestone_delete", args=[self.project.pk, self.ms.pk])

    def test_owner_edits_and_completion_timestamp_set(self):
        self.login(self.owner)
        self.assertEqual(self.client.get(self._edit_url()).status_code, 200)
        resp = self.client.post(self._edit_url(), {
            "title": "Foundation poured", "description": "Done", "target_date": "2026-12-01",
            "is_completed": "on", "order": 2,
        })
        self.assertRedirects(resp, reverse("planning:planner_project_detail", args=[self.project.pk]))
        self.ms.refresh_from_db()
        self.assertEqual(self.ms.title, "Foundation poured")
        self.assertEqual(self.ms.target_date, date(2026, 12, 1))
        self.assertTrue(self.ms.is_completed)
        self.assertIsNotNone(self.ms.completed_at)

    def test_unchecking_completed_clears_timestamp(self):
        self.ms.is_completed = True
        self.ms.save()
        self.login(self.owner)
        self.client.post(self._edit_url(), {"title": "Foundation", "order": 1})
        self.ms.refresh_from_db()
        self.assertFalse(self.ms.is_completed)
        self.assertIsNone(self.ms.completed_at)

    def test_admin_edit_redirects_to_admin_detail(self):
        self.login(self.admin)
        resp = self.client.post(self._edit_url(), {"title": "Renamed", "order": 1})
        self.assertRedirects(resp, reverse("planning:admin_project_detail", args=[self.project.pk]))

    def test_invalid_form_rerenders(self):
        self.login(self.owner)
        resp = self.client.post(self._edit_url(), {"title": "", "order": 1})
        self.assertEqual(resp.status_code, 200)
        self.ms.refresh_from_db()
        self.assertEqual(self.ms.title, "Foundation")

    def test_stranger_and_viewer_blocked(self):
        for user in (self.stranger, self.viewer):
            self.client.logout()
            self.login(user)
            self.assertEqual(self.client.post(self._edit_url(), {"title": "X", "order": 1}).status_code, 403)
            self.assertEqual(self.client.post(self._delete_url()).status_code, 403)
        self.assertTrue(ProjectMilestone.objects.filter(pk=self.ms.pk, title="Foundation").exists())

    def test_milestone_must_belong_to_project(self):
        self.login(self.admin)
        url = reverse("planning:milestone_edit", args=[self.project.pk, 9999])
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_delete_requires_post_and_removes(self):
        self.login(self.owner)
        self.assertEqual(self.client.get(self._delete_url()).status_code, 405)
        self.assertTrue(ProjectMilestone.objects.filter(pk=self.ms.pk).exists())
        resp = self.client.post(self._delete_url())
        self.assertEqual(resp.status_code, 302)
        self.assertFalse(ProjectMilestone.objects.filter(pk=self.ms.pk).exists())

    def test_buttons_shown_to_owner_and_admin_only(self):
        self.login(self.owner)
        self.assertContains(self.client.get(reverse("planning:planner_project_detail", args=[self.project.pk])), self._edit_url())
        self.client.logout()
        self.login(self.admin)
        self.assertContains(self.client.get(reverse("planning:admin_project_detail", args=[self.project.pk])), self._edit_url())
