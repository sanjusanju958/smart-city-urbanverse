"""
UrbanVerse - Self-service profile editing tests.
"""

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from core.models import AuditLog


class ProfileEditTests(TestCase):
    def setUp(self):
        self.pw = "ProfilePass2026!"
        self.user = User.objects.create_user(
            "prof_user", "prof@uv.local", self.pw, role=User.Role.PLANNER,
            first_name="Old", last_name="Name",
        )
        self.other = User.objects.create_user("prof_other", "taken@uv.local", self.pw, role=User.Role.VIEWER)
        self.url = reverse("accounts:profile_edit")

    def test_requires_login(self):
        resp = self.client.get(self.url)
        self.assertEqual(resp.status_code, 302)
        self.assertIn("login", resp["Location"])

    def test_get_prefills_form(self):
        self.client.login(username="prof_user", password=self.pw)
        resp = self.client.get(self.url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'value="Old"')
        self.assertContains(resp, "prof@uv.local")

    def test_update_name_and_email(self):
        self.client.login(username="prof_user", password=self.pw)
        resp = self.client.post(self.url, {"first_name": "New", "last_name": "Person", "email": "new@uv.local"})
        self.assertRedirects(resp, reverse("accounts:profile"))
        self.user.refresh_from_db()
        self.assertEqual((self.user.first_name, self.user.last_name, self.user.email), ("New", "Person", "new@uv.local"))
        self.assertTrue(AuditLog.objects.filter(action_type=AuditLog.ActionType.USER_UPDATE, user=self.user).exists())

    def test_duplicate_email_rejected_case_insensitively(self):
        self.client.login(username="prof_user", password=self.pw)
        resp = self.client.post(self.url, {"first_name": "A", "last_name": "B", "email": "TAKEN@uv.local"})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "already exists")
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "prof@uv.local")

    def test_own_email_resubmission_allowed(self):
        self.client.login(username="prof_user", password=self.pw)
        resp = self.client.post(self.url, {"first_name": "Same", "last_name": "Mail", "email": "prof@uv.local"})
        self.assertRedirects(resp, reverse("accounts:profile"))

    def test_blank_email_rejected(self):
        self.client.login(username="prof_user", password=self.pw)
        resp = self.client.post(self.url, {"first_name": "A", "last_name": "B", "email": ""})
        self.assertEqual(resp.status_code, 200)
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "prof@uv.local")

    def test_cannot_escalate_role_or_change_username(self):
        self.client.login(username="prof_user", password=self.pw)
        self.client.post(self.url, {
            "first_name": "Evil", "last_name": "User", "email": "prof@uv.local",
            "role": "ADMIN", "username": "hacker", "is_superuser": "on", "is_staff": "on",
        })
        self.user.refresh_from_db()
        self.assertEqual(self.user.role, User.Role.PLANNER)
        self.assertEqual(self.user.username, "prof_user")
        self.assertFalse(self.user.is_superuser)
        self.assertFalse(self.user.is_staff)

    def test_only_edits_own_account(self):
        self.client.login(username="prof_user", password=self.pw)
        self.client.post(self.url, {"first_name": "X", "last_name": "Y", "email": "prof@uv.local"})
        self.other.refresh_from_db()
        self.assertEqual(self.other.email, "taken@uv.local")

    def test_profile_page_links_to_edit(self):
        self.client.login(username="prof_user", password=self.pw)
        self.assertContains(self.client.get(reverse("accounts:profile")), self.url)

    def test_available_to_every_role(self):
        for role in User.Role.values:
            u = User.objects.create_user(f"r_{role.lower()}", f"{role.lower()}@r.local", self.pw, role=role)
            self.client.logout()
            self.client.login(username=u.username, password=self.pw)
            self.assertEqual(self.client.get(self.url).status_code, 200, role)
