"""
UrbanVerse - Automated Test Suite for Accounts & Authentication
Phase 1 & Phase 2: Role-Based Access Control, Authentication, Sessions, and User Management.
"""

from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.conf import settings
from django.utils import timezone

from core.models import City, Department
from planning.models import Project, ProjectMilestone

User = get_user_model()


class UserModelTests(TestCase):
    """
    Unit tests for UrbanVerse custom User model and role-based designations.
    """

    def test_create_user_with_default_role(self):
        user = User.objects.create_user(
            username="citizen_jane",
            email="jane@example.com",
            password="SecurePassword123!",
        )
        self.assertEqual(user.role, User.Role.VIEWER)
        self.assertEqual(str(user), "citizen_jane (Viewer)")
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertTrue(user.is_active)

    def test_create_user_with_specific_roles(self):
        roles_to_test = [
            (User.Role.ADMIN, "Admin"),
            (User.Role.PLANNER, "Government Planner"),
            (User.Role.ANALYST, "Urban Analyst"),
            (User.Role.VIEWER, "Viewer"),
        ]
        for role_val, display_label in roles_to_test:
            username = f"user_{role_val.lower()}"
            user = User.objects.create_user(
                username=username,
                email=f"{username}@example.com",
                password="SecurePassword123!",
                role=role_val,
            )
            self.assertEqual(user.role, role_val)
            self.assertEqual(str(user), f"{username} ({display_label})")

    def test_create_superuser(self):
        admin_user = User.objects.create_superuser(
            username="super_admin",
            email="admin@example.com",
            password="SuperPassword123!",
            role=User.Role.ADMIN,
        )
        self.assertEqual(admin_user.role, User.Role.ADMIN)
        self.assertTrue(admin_user.is_staff)
        self.assertTrue(admin_user.is_superuser)
        self.assertTrue(admin_user.is_active)


class LoginAuthenticationTests(TestCase):
    """
    Tests for user authentication, multi-identifier login (username or email),
    validation, and session persistence.
    """

    def setUp(self):
        self.password = "ValidPass123!"
        self.user = User.objects.create_user(
            username="testuser",
            email="testuser@urbanverse.local",
            password=self.password,
            role=User.Role.PLANNER,
        )
        self.inactive_user = User.objects.create_user(
            username="inactiveuser",
            email="inactive@urbanverse.local",
            password=self.password,
            role=User.Role.VIEWER,
            is_active=False,
        )

    def test_login_page_renders_successfully(self):
        response = self.client.get(reverse("accounts:login"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "UrbanVerse")
        self.assertContains(response, "Email or Username")

    def test_valid_login_via_username(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username_or_email": "testuser", "password": self.password},
        )
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse("accounts:planner_dashboard"))
        # Verify authenticated session exists
        self.assertIn("_auth_user_id", self.client.session)
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.user.id)

    def test_valid_login_via_email(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username_or_email": "testuser@urbanverse.local", "password": self.password},
        )
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse("accounts:planner_dashboard"))
        self.assertIn("_auth_user_id", self.client.session)

    def test_invalid_password_rejected(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username_or_email": "testuser", "password": "WrongPassword!"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertContains(response, "Invalid credentials")

    def test_unknown_username_rejected(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username_or_email": "nonexistent_user", "password": self.password},
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertContains(response, "Invalid credentials")

    def test_inactive_account_rejected(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username_or_email": "inactiveuser", "password": self.password},
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertContains(response, "deactivated")

    def test_missing_credentials_rejected(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username_or_email": "", "password": ""},
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_remember_me_session_persistence(self):
        # Without remember_me: expires on browser close
        self.client.post(
            reverse("accounts:login"),
            {"username_or_email": "testuser", "password": self.password},
        )
        self.assertTrue(self.client.session.get_expire_at_browser_close())

        # With remember_me: persistent session (14 days = 1,209,600s)
        self.client.logout()
        self.client.post(
            reverse("accounts:login"),
            {"username_or_email": "testuser", "password": self.password, "remember_me": "on"},
        )
        self.assertFalse(self.client.session.get_expire_at_browser_close())
        self.assertEqual(self.client.session.get_expiry_age(), 1209600)

    def test_safe_next_url_redirection(self):
        response = self.client.post(
            reverse("accounts:login") + "?next=/health/",
            {"username_or_email": "testuser", "password": self.password},
        )
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, "/health/")

    def test_open_redirect_prevented(self):
        response = self.client.post(
            reverse("accounts:login") + "?next=https://malicious-external-site.com",
            {"username_or_email": "testuser", "password": self.password},
        )
        self.assertEqual(response.status_code, 302)
        # Malicious next URL is stripped; redirects to role dashboard
        self.assertRedirects(response, reverse("accounts:planner_dashboard"))


class RoleRedirectionTests(TestCase):
    """
    Tests for centralized role-based login redirection.
    """

    def setUp(self):
        self.password = "RolePass123!"
        self.admin = User.objects.create_superuser("admin_user", "admin@uv.local", self.password, role=User.Role.ADMIN)
        self.planner = User.objects.create_user("planner_user", "planner@uv.local", self.password, role=User.Role.PLANNER)
        self.analyst = User.objects.create_user("analyst_user", "analyst@uv.local", self.password, role=User.Role.ANALYST)
        self.viewer = User.objects.create_user("viewer_user", "viewer@uv.local", self.password, role=User.Role.VIEWER)

    def test_admin_redirection(self):
        self.client.login(username="admin_user", password=self.password)
        response = self.client.get(reverse("accounts:role_redirect"))
        self.assertRedirects(response, reverse("accounts:admin_dashboard"))

    def test_planner_redirection(self):
        self.client.login(username="planner_user", password=self.password)
        response = self.client.get(reverse("accounts:role_redirect"))
        self.assertRedirects(response, reverse("accounts:planner_dashboard"))

    def test_analyst_redirection(self):
        self.client.login(username="analyst_user", password=self.password)
        response = self.client.get(reverse("accounts:role_redirect"))
        self.assertRedirects(response, reverse("accounts:analyst_dashboard"))

    def test_viewer_redirection(self):
        self.client.login(username="viewer_user", password=self.password)
        response = self.client.get(reverse("accounts:role_redirect"))
        self.assertRedirects(response, reverse("accounts:viewer_dashboard"))


class RoleAuthorizationTests(TestCase):
    """
    Server-side Role-Based Access Control (RBAC) tests.
    Verifies that URL tampering and cross-role access attempts are blocked with HTTP 403.
    """

    def setUp(self):
        self.password = "AuthPass123!"
        self.admin = User.objects.create_superuser("admin_u", "admin@uv.local", self.password, role=User.Role.ADMIN)
        self.planner = User.objects.create_user("planner_u", "planner@uv.local", self.password, role=User.Role.PLANNER)
        self.analyst = User.objects.create_user("analyst_u", "analyst@uv.local", self.password, role=User.Role.ANALYST)
        self.viewer = User.objects.create_user("viewer_u", "viewer@uv.local", self.password, role=User.Role.VIEWER)
        self.inactive = User.objects.create_user("inactive_u", "inactive@uv.local", self.password, role=User.Role.PLANNER, is_active=False)

    def test_unauthenticated_user_redirected_to_login(self):
        response = self.client.get(reverse("accounts:admin_dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response.url)

    def test_correct_role_access_granted(self):
        self.client.login(username="admin_u", password=self.password)
        response = self.client.get(reverse("accounts:admin_dashboard"))
        self.assertEqual(response.status_code, 200)

        self.client.login(username="planner_u", password=self.password)
        response = self.client.get(reverse("accounts:planner_dashboard"))
        self.assertEqual(response.status_code, 200)

        self.client.login(username="analyst_u", password=self.password)
        response = self.client.get(reverse("accounts:analyst_dashboard"))
        self.assertEqual(response.status_code, 200)

        self.client.login(username="viewer_u", password=self.password)
        response = self.client.get(reverse("accounts:viewer_dashboard"))
        self.assertEqual(response.status_code, 200)

    def test_wrong_role_access_denied_with_http_403(self):
        # Viewer attempting to access Admin dashboard receives HTTP 403
        self.client.login(username="viewer_u", password=self.password)
        response = self.client.get(reverse("accounts:admin_dashboard"))
        self.assertEqual(response.status_code, 403)
        self.assertContains(response, "Access Restricted", status_code=403)

        # Viewer attempting to access Planner dashboard receives HTTP 403
        response = self.client.get(reverse("accounts:planner_dashboard"))
        self.assertEqual(response.status_code, 403)

        # Planner attempting to access Analyst dashboard receives HTTP 403
        self.client.login(username="planner_u", password=self.password)
        response = self.client.get(reverse("accounts:analyst_dashboard"))
        self.assertEqual(response.status_code, 403)

    def test_inactive_user_access_denied(self):
        from django.test import RequestFactory
        from django.http import HttpResponse
        from accounts.permissions import role_required

        # 1. Via test client, inactive user session cannot access protected page
        self.client.force_login(self.inactive)
        response = self.client.get(reverse("accounts:planner_dashboard"))
        self.assertIn(response.status_code, [302, 403])
        self.assertNotEqual(response.status_code, 200)

        # 2. Server-side decorator directly returns HTTP 403 for inactive user
        factory = RequestFactory()
        req = factory.get("/dashboard/planner/")
        req.user = self.inactive

        @role_required(User.Role.PLANNER)
        def dummy_view(request):
            return HttpResponse("OK")

        resp = dummy_view(req)
        self.assertEqual(resp.status_code, 403)


class LogoutTests(TestCase):
    """
    Tests for secure session termination via POST and cache invalidation.
    """

    def setUp(self):
        self.password = "LogoutPass123!"
        self.user = User.objects.create_user("logout_u", "logout@uv.local", self.password, role=User.Role.PLANNER)

    def test_successful_post_logout(self):
        self.client.login(username="logout_u", password=self.password)
        self.assertIn("_auth_user_id", self.client.session)

        response = self.client.post(reverse("accounts:logout"))
        self.assertEqual(response.status_code, 302)
        # Logout deliberately lands on the root login page with a one-time flag
        # that lets the login screen play its intro animation exactly once.
        self.assertRedirects(response, "/login/?logged_out=1", fetch_redirect_response=False)

        # Verify session is invalidated
        self.assertNotIn("_auth_user_id", self.client.session)

        # Verify cache-control headers prevent browser history leak
        self.assertIn("no-cache", response.headers.get("Cache-Control", ""))

    def test_protected_page_inaccessible_after_logout(self):
        self.client.login(username="logout_u", password=self.password)
        self.client.post(reverse("accounts:logout"))

        # Attempt to access previously accessible page
        response = self.client.get(reverse("accounts:planner_dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response.url)


class UserManagementTests(TestCase):
    """
    Tests for Administrator User Management interface:
    Listing, Search, Filter, Creation, Editing, and Status Toggle.
    """

    def setUp(self):
        self.password = "ManagePass123!"
        self.admin = User.objects.create_superuser("admin_mgr", "admin_mgr@uv.local", self.password, role=User.Role.ADMIN)
        self.planner = User.objects.create_user("planner_alice", "alice@uv.local", self.password, role=User.Role.PLANNER)
        self.viewer = User.objects.create_user("viewer_bob", "bob@uv.local", self.password, role=User.Role.VIEWER)

    def test_admin_can_view_user_list(self):
        self.client.login(username="admin_mgr", password=self.password)
        response = self.client.get(reverse("accounts:user_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "planner_alice")
        self.assertContains(response, "viewer_bob")

    def test_admin_can_search_and_filter_users(self):
        self.client.login(username="admin_mgr", password=self.password)

        # Search by username
        response = self.client.get(reverse("accounts:user_list") + "?q=alice")
        self.assertContains(response, "planner_alice")
        self.assertNotContains(response, "viewer_bob")

        # Filter by role
        response = self.client.get(reverse("accounts:user_list") + "?role=VIEWER")
        self.assertContains(response, "viewer_bob")
        self.assertNotContains(response, "planner_alice")

    def test_admin_can_create_user(self):
        self.client.login(username="admin_mgr", password=self.password)
        post_data = {
            "username": "new_analyst",
            "email": "analyst@uv.local",
            "first_name": "Carol",
            "last_name": "Danvers",
            "role": User.Role.ANALYST,
            "is_active": True,
            "password": "StrongNewPass123!",
            "password_confirm": "StrongNewPass123!",
        }
        response = self.client.post(reverse("accounts:user_create"), post_data)
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse("accounts:user_list"))

        created = User.objects.filter(username="new_analyst").first()
        self.assertIsNotNone(created)
        self.assertEqual(created.role, User.Role.ANALYST)
        self.assertTrue(created.check_password("StrongNewPass123!"))

    def test_admin_can_edit_user(self):
        self.client.login(username="admin_mgr", password=self.password)
        edit_data = {
            "username": "planner_alice",
            "email": "alice_updated@uv.local",
            "first_name": "Alice",
            "last_name": "Smith",
            "role": User.Role.ANALYST,  # Promoted/Changed to Analyst
            "is_active": True,
        }
        response = self.client.post(reverse("accounts:user_edit", args=[self.planner.id]), edit_data)
        self.assertEqual(response.status_code, 302)

        self.planner.refresh_from_db()
        self.assertEqual(self.planner.role, User.Role.ANALYST)
        self.assertEqual(self.planner.email, "alice_updated@uv.local")

    def test_admin_can_toggle_user_status(self):
        self.client.login(username="admin_mgr", password=self.password)
        self.assertTrue(self.planner.is_active)

        # Deactivate
        response = self.client.post(reverse("accounts:user_toggle_status", args=[self.planner.id]))
        self.assertEqual(response.status_code, 302)
        self.planner.refresh_from_db()
        self.assertFalse(self.planner.is_active)

        # Reactivate
        response = self.client.post(reverse("accounts:user_toggle_status", args=[self.planner.id]))
        self.assertEqual(response.status_code, 302)
        self.planner.refresh_from_db()
        self.assertTrue(self.planner.is_active)

    def test_admin_cannot_deactivate_self(self):
        self.client.login(username="admin_mgr", password=self.password)
        response = self.client.post(reverse("accounts:user_toggle_status", args=[self.admin.id]))
        self.assertEqual(response.status_code, 302)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

    def test_non_admin_cannot_access_user_management(self):
        # Planner attempts to access user list
        self.client.login(username="planner_alice", password=self.password)
        response = self.client.get(reverse("accounts:user_list"))
        self.assertEqual(response.status_code, 403)

        # Viewer attempts to access user creation
        self.client.login(username="viewer_bob", password=self.password)
        response = self.client.get(reverse("accounts:user_create"))
        self.assertEqual(response.status_code, 403)


class PasswordManagementTests(TestCase):
    """
    Tests for self-service password change.
    """

    def setUp(self):
        self.password = "OldPass123!"
        self.user = User.objects.create_user("pass_user", "pass@uv.local", self.password, role=User.Role.VIEWER)

    def test_authenticated_user_can_change_password(self):
        self.client.login(username="pass_user", password=self.password)
        post_data = {
            "old_password": self.password,
            "new_password1": "BrandNewPass456!",
            "new_password2": "BrandNewPass456!",
        }
        response = self.client.post(reverse("accounts:password_change"), post_data)
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse("accounts:password_change_done"))

        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("BrandNewPass456!"))

    def test_password_change_mismatch_rejected(self):
        self.client.login(username="pass_user", password=self.password)
        post_data = {
            "old_password": self.password,
            "new_password1": "BrandNewPass456!",
            "new_password2": "DifferentPass789!",
        }
        response = self.client.post(reverse("accounts:password_change"), post_data)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "match")


class AdminDashboardMetricsTests(TestCase):
    """
    Tests for Admin Dashboard metrics, live query aggregations, and Chart.js payloads.
    """

    def setUp(self):
        from decimal import Decimal
        from core.models import City, Department, AuditLog
        from planning.models import Project

        self.password = "DashAdminPass1!"
        self.admin = User.objects.create_superuser(
            username="dash_admin",
            email="dash_admin@urbanverse.local",
            password=self.password,
            role=User.Role.ADMIN,
        )
        self.planner = User.objects.create_user(
            username="dash_planner",
            email="planner@urbanverse.local",
            password=self.password,
            role=User.Role.PLANNER,
        )

        self.city = City.objects.create(
            name="Indore Smart Hub",
            state="Madhya Pradesh",
            country="India",
            population=3300000,
            geographic_area=Decimal("276.00"),
        )
        self.dept = Department.objects.create(
            name="Clean Urban Sanitation",
            code="SANITATION",
            city=self.city,
        )
        self.project = Project.objects.create(
            title="Bio-Methanation Grid",
            city=self.city,
            department=self.dept,
            category=Project.Category.SUSTAINABILITY,
            status=Project.Status.PENDING_REVIEW,
            budget=Decimal("5000000.00"),
            created_by=self.planner,
        )

    def test_admin_dashboard_renders_live_kpis_and_charts(self):
        self.client.login(username="dash_admin", password=self.password)
        response = self.client.get(reverse("accounts:admin_dashboard"))
        self.assertEqual(response.status_code, 200)

        # 8 KPI metrics in context
        self.assertEqual(response.context["total_cities"], 1)
        self.assertEqual(response.context["total_departments"], 1)
        self.assertEqual(response.context["total_projects"], 1)
        self.assertEqual(response.context["pending_approvals"], 1)
        self.assertEqual(response.context["approved_projects"], 0)
        self.assertEqual(response.context["in_progress_projects"], 0)
        self.assertEqual(response.context["completed_projects"], 0)

        # Chart.js JSON payloads present in HTML
        self.assertContains(response, "projectStatusChart")
        self.assertContains(response, "projectCategoryChart")
        self.assertContains(response, "Bio-Methanation Grid")
        self.assertContains(response, "Indore Smart Hub")

    def test_non_admin_cannot_access_admin_dashboard(self):
        self.client.login(username="dash_planner", password=self.password)
        response = self.client.get(reverse("accounts:admin_dashboard"))
        self.assertEqual(response.status_code, 403)


class PlannerDashboardTests(TestCase):
    """
    Phase 5: Automated tests for Government Planner Dashboard live metrics,
    Chart.js payloads, and strict portfolio isolation.
    """

    def setUp(self):
        self.password = "PlannerSecure2026!"
        self.planner_a = User.objects.create_user(
            username="planner_alpha",
            email="planner_a@urbanverse.local",
            password=self.password,
            role=User.Role.PLANNER,
        )
        self.planner_b = User.objects.create_user(
            username="planner_beta",
            email="planner_b@urbanverse.local",
            password=self.password,
            role=User.Role.PLANNER,
        )
        self.viewer = User.objects.create_user(
            username="viewer_user",
            email="viewer@urbanverse.local",
            password=self.password,
            role=User.Role.VIEWER,
        )

        self.city_1 = City.objects.create(
            name="Varanasi Smart Heritage",
            state="Uttar Pradesh",
            country="India",
            population=1400000,
            geographic_area=Decimal("112.26"),
        )
        self.city_2 = City.objects.create(
            name="Surat Coastal Hub",
            state="Gujarat",
            country="India",
            population=4500000,
            geographic_area=Decimal("326.50"),
        )

        # Projects for Planner A: 1 Draft, 1 Pending, 1 Approved, 1 In Progress, 1 Rejected
        self.proj_a_draft = Project.objects.create(
            title="Alpha Ghat Restoration",
            city=self.city_1,
            category=Project.Category.OTHER,
            status=Project.Status.DRAFT,
            budget=Decimal("1200000.00"),
            created_by=self.planner_a,
        )
        self.proj_a_pending = Project.objects.create(
            title="Alpha Riverwalk Solarization",
            city=self.city_1,
            category=Project.Category.SUSTAINABILITY,
            status=Project.Status.PENDING_REVIEW,
            budget=Decimal("2500000.00"),
            created_by=self.planner_a,
        )
        self.proj_a_approved = Project.objects.create(
            title="Alpha Electric Ferry Terminal",
            city=self.city_1,
            category=Project.Category.TRANSPORTATION,
            status=Project.Status.APPROVED,
            budget=Decimal("4000000.00"),
            created_by=self.planner_a,
        )
        self.proj_a_inprogress = Project.objects.create(
            title="Alpha Smart Water Metering",
            city=self.city_1,
            category=Project.Category.WATER_SANITATION,
            status=Project.Status.IN_PROGRESS,
            budget=Decimal("3000000.00"),
            created_by=self.planner_a,
        )
        self.proj_a_rejected = Project.objects.create(
            title="Alpha High-Density Tower",
            city=self.city_2,
            category=Project.Category.HOUSING,
            status=Project.Status.REJECTED,
            admin_feedback="Exceeds seismic coastal setback limits. Please revise.",
            budget=Decimal("15000000.00"),
            created_by=self.planner_a,
        )

        # Projects for Planner B (Must NOT bleed into Planner A's metrics)
        self.proj_b_draft = Project.objects.create(
            title="Beta Private Blueprint",
            city=self.city_2,
            category=Project.Category.SMART_GOVERNANCE,
            status=Project.Status.DRAFT,
            budget=Decimal("9900000.00"),
            created_by=self.planner_b,
        )
        self.proj_b_approved = Project.objects.create(
            title="Beta Public Transit",
            city=self.city_2,
            category=Project.Category.TRANSPORTATION,
            status=Project.Status.APPROVED,
            budget=Decimal("8000000.00"),
            created_by=self.planner_b,
        )

        # Milestone for Planner A's in-progress project
        self.milestone_a = ProjectMilestone.objects.create(
            project=self.proj_a_inprogress,
            title="Phase 1 Sensor Installation",
            target_date=timezone.now().date() + timezone.timedelta(days=14),
            is_completed=False,
            order=1,
        )

    def test_planner_accesses_dashboard_with_strictly_isolated_metrics(self):
        self.client.login(username="planner_alpha", password=self.password)
        response = self.client.get(reverse("accounts:planner_dashboard"))
        self.assertEqual(response.status_code, 200)

        # Check 8 KPI counts strictly reflect Planner A's 5 projects
        self.assertEqual(response.context["my_total_projects"], 5)
        self.assertEqual(response.context["draft_projects"], 1)
        self.assertEqual(response.context["pending_review_projects"], 1)
        self.assertEqual(response.context["approved_projects"], 1)
        self.assertEqual(response.context["in_progress_projects"], 1)
        self.assertEqual(response.context["completed_projects"], 0)
        self.assertEqual(response.context["rejected_projects"], 1)
        self.assertEqual(response.context["on_hold_projects"], 0)

        # Planner B's projects must not be included
        self.assertNotContains(response, "Beta Private Blueprint")
        self.assertContains(response, "Alpha Ghat Restoration")
        self.assertContains(response, "Alpha Riverwalk Solarization")

        # Upcoming milestones & admin feedback queue
        self.assertContains(response, "Phase 1 Sensor Installation")
        self.assertContains(response, "Exceeds seismic coastal setback limits")

        # Status distribution Chart.js data
        self.assertIn("status_distribution_json", response.context)
        self.assertContains(response, "plannerStatusChart")

    def test_non_planner_cannot_access_planner_dashboard(self):
        self.client.login(username="viewer_user", password=self.password)
        response = self.client.get(reverse("accounts:planner_dashboard"))
        self.assertEqual(response.status_code, 403)


class AnalystDashboardTests(TestCase):
    """
    Phase 6: Automated tests for Urban Analyst Dashboard.
    """

    def setUp(self):
        self.password = "AnalystPass2026!"
        self.analyst = User.objects.create_user(
            username="analyst_board_user",
            email="analyst_board@urbanverse.local",
            password=self.password,
            role=User.Role.ANALYST,
        )
        self.viewer = User.objects.create_user(
            username="viewer_board_user",
            email="viewer_board@urbanverse.local",
            password=self.password,
            role=User.Role.VIEWER,
        )

        from django.core.files.uploadedfile import SimpleUploadedFile
        from datahub.models import Dataset, DataValidationReport
        from analytics.models import AnalyticsModelRun, DataInsight

        f = SimpleUploadedFile("ds.csv", b"a,b\n1,2\n3,4\n", content_type="text/csv")
        self.dataset = Dataset.objects.create(
            title="Dashboard Traffic Stats",
            category=Dataset.Category.TRANSPORTATION,
            file=f,
            uploaded_by=self.analyst,
            row_count=2,
            column_count=2,
            status=Dataset.Status.VALIDATED,
        )

        DataValidationReport.objects.create(
            dataset=self.dataset,
            validated_by=self.analyst,
            quality_score=95.5,
            total_records=2,
            valid_records=2,
            invalid_records=0,
        )

        AnalyticsModelRun.objects.create(
            title="Traffic Volume Run",
            domain=AnalyticsModelRun.Domain.TRANSPORTATION,
            dataset=self.dataset,
            executed_by=self.analyst,
            is_published=True,
        )

        DataInsight.objects.create(
            title="Congestion Spike",
            insight_type=DataInsight.InsightType.ANOMALY,
            dataset=self.dataset,
            created_by=self.analyst,
        )

    def test_analyst_accesses_dashboard_with_live_kpis(self):
        self.client.login(username="analyst_board_user", password=self.password)
        url = reverse("accounts:analyst_dashboard")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.context["total_datasets"], 1)
        self.assertEqual(response.context["total_records_analyzed"], 2)
        self.assertEqual(response.context["available_analytics_reports"], 1)
        self.assertEqual(response.context["recent_ai_insights_count"], 1)
        self.assertEqual(response.context["avg_quality_score"], 95.5)

        self.assertIn("status_labels_json", response.context)
        self.assertIn("cat_labels_json", response.context)
        self.assertContains(response, "Dashboard Traffic Stats")

    def test_viewer_cannot_access_analyst_dashboard(self):
        self.client.login(username="viewer_board_user", password=self.password)
        url = reverse("accounts:analyst_dashboard")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 403)


class PublicViewerDashboardTests(TestCase):
    """
    Phase 7: Automated tests for Public Viewer Dashboard.
    """

    def setUp(self):
        self.password = "ViewerBoardPass2026!"
        self.viewer = User.objects.create_user(
            username="citizen_viewer_board",
            email="citizen_board@urbanverse.local",
            password=self.password,
            role=User.Role.VIEWER,
        )
        self.planner = User.objects.create_user(
            username="planner_board_user",
            email="planner_board@urbanverse.local",
            password=self.password,
            role=User.Role.PLANNER,
        )

        from core.models import City
        from planning.models import Project, SustainabilityInitiative
        from reports.models import PublishedReport

        self.city = City.objects.create(
            name="Hubballi Smart Corridor",
            state="Karnataka",
            country="India",
            population=1000000,
            geographic_area=Decimal("150.00"),
        )

        # Public project
        self.approved_proj = Project.objects.create(
            title="Hubballi Green Ring Road",
            city=self.city,
            category=Project.Category.TRANSPORTATION,
            status=Project.Status.APPROVED,
            budget=Decimal("8000000.00"),
            created_by=self.planner,
        )

        # Private draft project
        self.draft_proj = Project.objects.create(
            title="Classified Secret Expressway",
            city=self.city,
            category=Project.Category.TRANSPORTATION,
            status=Project.Status.DRAFT,
            budget=Decimal("40000000.00"),
            created_by=self.planner,
        )

        # Sustainability
        SustainabilityInitiative.objects.create(
            title="Clean Lake Project",
            city=self.city,
            focus_area=SustainabilityInitiative.FocusArea.WATER_CONSERVATION,
            status=SustainabilityInitiative.Status.ACTIVE,
            created_by=self.planner,
        )

        # Published report
        PublishedReport.objects.create(
            title="Hubballi Public Bulletin 2026",
            report_category=PublishedReport.ReportCategory.PROJECT_SUMMARY,
            is_public=True,
            published_by=self.planner,
        )

    def test_viewer_accesses_transparency_dashboard(self):
        self.client.login(username="citizen_viewer_board", password=self.password)
        url = reverse("accounts:viewer_dashboard")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.context["total_public_projects"], 1)
        self.assertEqual(response.context["approved_projects_count"], 1)
        self.assertEqual(response.context["published_sustainability_count"], 1)
        self.assertEqual(response.context["published_reports_count"], 1)

        # Public project must appear
        self.assertContains(response, "Hubballi Green Ring Road")

        # Secret draft project must NEVER appear
        self.assertNotContains(response, "Classified Secret Expressway")

    def test_viewer_cannot_access_admin_or_planner_dashboards(self):
        self.client.login(username="citizen_viewer_board", password=self.password)
        self.assertEqual(self.client.get(reverse("accounts:admin_dashboard")).status_code, 403)
        self.assertEqual(self.client.get(reverse("accounts:planner_dashboard")).status_code, 403)



