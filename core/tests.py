"""
UrbanVerse - Automated Test Suite for Phase 3 Application Shell & Navigation
Verifies common topbar, role-specific sidebars, active states, RBAC enforcement, and responsive layout.
"""

from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from core.navigation import (
    ADMIN_NAV,
    PLANNER_NAV,
    ANALYST_NAV,
    VIEWER_NAV,
    get_navigation_for_user,
)

User = get_user_model()


class CoreViewsTests(TestCase):
    """
    Unit tests for UrbanVerse foundation endpoints.
    """

    def test_health_check_endpoint_returns_json(self):
        response = self.client.get(reverse("health_check"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers.get("Content-Type"), "application/json")

        data = response.json()
        self.assertEqual(data.get("status"), "success")
        self.assertEqual(data.get("application"), "UrbanVerse")
        self.assertEqual(data.get("message"), "UrbanVerse backend is running")

    def test_home_page_renders_successfully(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "UrbanVerse")


class SidebarNavigationUnitTests(TestCase):
    """
    Unit tests for centralized navigation configuration structures.
    """

    def setUp(self):
        self.password = "NavPass123!"
        self.admin = User.objects.create_superuser("nav_admin", "admin@uv.local", self.password, role=User.Role.ADMIN)
        self.planner = User.objects.create_user("nav_planner", "planner@uv.local", self.password, role=User.Role.PLANNER)
        self.analyst = User.objects.create_user("nav_analyst", "analyst@uv.local", self.password, role=User.Role.ANALYST)
        self.viewer = User.objects.create_user("nav_viewer", "viewer@uv.local", self.password, role=User.Role.VIEWER)

    def test_admin_sidebar_exact_eight_buttons(self):
        admin_nav = get_navigation_for_user(self.admin)
        self.assertEqual(len(admin_nav), 8)

        titles = [item["title"] for item in admin_nav]
        expected_titles = [
            "Dashboard",
            "User Management",
            "City Management",
            "Department Management",
            "Project Management",
            "AI Monitoring",
            "Reports & Analytics",
            "Audit & Security",
        ]
        self.assertEqual(titles, expected_titles)

        # Verify restrictions: Dataset Management, Urban Analytics, Notifications MUST NOT be main Admin buttons
        self.assertNotIn("Dataset Management", titles)
        self.assertNotIn("Urban Analytics", titles)
        self.assertNotIn("Notifications", titles)

        # Project Management is a single entry; its lifecycle views (Pending, Approved,
        # In Progress, Completed, Rejected / On Hold) are tabs on the project catalog page.
        project_mgmt = next(item for item in admin_nav if item["title"] == "Project Management")
        self.assertFalse(project_mgmt["has_subitems"])

    def test_planner_sidebar_exact_eight_buttons(self):
        planner_nav = get_navigation_for_user(self.planner)
        self.assertEqual(len(planner_nav), 8)

        titles = [item["title"] for item in planner_nav]
        expected_titles = [
            "Dashboard",
            "City Planning",
            "My Projects",
            "All Projects",
            "Infrastructure Planning",
            "AI Planning Assistant",
            "Sustainability",
            "Reports",
        ]
        self.assertEqual(titles, expected_titles)

    def test_analyst_sidebar_exact_eight_buttons(self):
        analyst_nav = get_navigation_for_user(self.analyst)
        self.assertEqual(len(analyst_nav), 8)

        titles = [item["title"] for item in analyst_nav]
        expected_titles = [
            "Dashboard",
            "Dataset Management",
            "Data Validation",
            "Urban Analytics",
            "AI Data Insights",
            "Visualization",
            "Sustainability Analytics",
            "Reports",
        ]
        self.assertEqual(titles, expected_titles)

    def test_viewer_sidebar_exact_six_buttons(self):
        viewer_nav = get_navigation_for_user(self.viewer)
        self.assertEqual(len(viewer_nav), 6)

        titles = [item["title"] for item in viewer_nav]
        expected_titles = [
            "Dashboard",
            "City Projects",
            "Urban Analytics",
            "Sustainability",
            "AI Recommendations",
            "Reports",
        ]
        self.assertEqual(titles, expected_titles)


class DashboardShellRenderingTests(TestCase):
    """
    Integration tests for Topbar, Sidebar rendering, Active States, and Mobile markup.
    """

    def setUp(self):
        self.password = "ShellPass123!"
        self.admin = User.objects.create_superuser("shell_admin", "admin@uv.local", self.password, role=User.Role.ADMIN)
        self.planner = User.objects.create_user("shell_planner", "planner@uv.local", self.password, role=User.Role.PLANNER)
        self.analyst = User.objects.create_user("shell_analyst", "analyst@uv.local", self.password, role=User.Role.ANALYST)
        self.viewer = User.objects.create_user("shell_viewer", "viewer@uv.local", self.password, role=User.Role.VIEWER)

    def test_common_topbar_elements_rendered(self):
        self.client.login(username="shell_planner", password=self.password)
        response = self.client.get(reverse("accounts:planner_dashboard"))
        self.assertEqual(response.status_code, 200)

        # 1. Profile
        self.assertContains(response, reverse("accounts:profile"))
        self.assertContains(response, "Profile")

        # 2. Notifications
        self.assertContains(response, reverse("core:notifications"))
        self.assertContains(response, "topbarNotificationsBtn")

        # 3. Logout POST form
        self.assertContains(response, reverse("accounts:logout"))
        self.assertContains(response, "Sign Out")

        # Display user name and role badge
        self.assertContains(response, "shell_planner")
        self.assertContains(response, "Government Planner")

        # Responsive sidebar toggle button
        self.assertContains(response, 'id="sidebarToggle"')
        self.assertContains(response, 'id="wrapper"')
        self.assertContains(response, 'id="sidebar-wrapper"')

    def test_admin_sidebar_html_rendering(self):
        self.client.login(username="shell_admin", password=self.password)
        response = self.client.get(reverse("accounts:admin_dashboard"))
        self.assertEqual(response.status_code, 200)

        # Verify all 8 admin buttons in HTML (note: "&" is HTML-escaped in markup)
        self.assertContains(response, "Dashboard")
        self.assertContains(response, "User Management")
        self.assertContains(response, "City Management")
        self.assertContains(response, "Department Management")
        self.assertContains(response, "Project Management")
        self.assertContains(response, "AI Monitoring")
        self.assertContains(response, "Reports &amp; Analytics")
        self.assertContains(response, "Audit &amp; Security")

        # Project Management links to the admin project catalog (lifecycle tabs live there)
        self.assertContains(response, 'href="/planning/admin/projects/"')

        # Ensure topbar items are NOT duplicated in sidebar
        # Settings, Help Center, Notifications should not be in the sidebar navigation links
        # Note: sidebar has its own id="sidebar-wrapper"
        content = response.content.decode("utf-8")
        sidebar_html = content[content.find('id="sidebar-wrapper"'):content.find('id="page-content-wrapper"')]
        self.assertNotIn("Settings", sidebar_html)
        self.assertNotIn("Help Center", sidebar_html)
        self.assertNotIn("Notifications", sidebar_html)

    def test_active_navigation_state_highlighting(self):
        self.client.login(username="shell_admin", password=self.password)
        response = self.client.get(reverse("accounts:admin_dashboard"))
        self.assertEqual(response.status_code, 200)
        # Dashboard item must be marked active
        self.assertContains(response, 'admin-sidebar-btn active')


class ModulePlaceholderAccessTests(TestCase):
    """
    Tests for server-side role permission checks on module placeholder endpoints.
    """

    def setUp(self):
        self.password = "ModPass123!"
        self.admin = User.objects.create_superuser("mod_admin", "admin@uv.local", self.password, role=User.Role.ADMIN)
        self.planner = User.objects.create_user("mod_planner", "planner@uv.local", self.password, role=User.Role.PLANNER)
        self.viewer = User.objects.create_user("mod_viewer", "viewer@uv.local", self.password, role=User.Role.VIEWER)

    def test_unauthenticated_access_redirects_to_login(self):
        response = self.client.get(reverse("core:module_placeholder", kwargs={"role_slug": "admin", "module_slug": "cities"}))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response.url)

        response = self.client.get(reverse("core:notifications"))
        self.assertEqual(response.status_code, 302)

        response = self.client.get(reverse("accounts:profile"))
        self.assertEqual(response.status_code, 302)

    def test_authorized_role_accesses_module_placeholder(self):
        self.client.login(username="mod_admin", password=self.password)
        response = self.client.get(reverse("core:module_placeholder", kwargs={"role_slug": "admin", "module_slug": "cities"}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Cities Management")
        self.assertContains(response, "Phase 4")

        self.client.login(username="mod_planner", password=self.password)
        response = self.client.get(reverse("core:module_placeholder", kwargs={"role_slug": "planner", "module_slug": "infrastructure-planning"}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Infrastructure Planning")

    def test_unauthorized_role_blocked_with_http_403(self):
        # Viewer attempts to access Admin Cities module
        self.client.login(username="mod_viewer", password=self.password)
        response = self.client.get(reverse("core:module_placeholder", kwargs={"role_slug": "admin", "module_slug": "cities"}))
        self.assertEqual(response.status_code, 403)
        self.assertContains(response, "Access Restricted", status_code=403)

        # Viewer attempts to access Planner Infrastructure module
        response = self.client.get(reverse("core:module_placeholder", kwargs={"role_slug": "planner", "module_slug": "infrastructure-planning"}))
        self.assertEqual(response.status_code, 403)
        self.assertContains(response, "Access Restricted", status_code=403)

    def test_topbar_endpoints_accessible_when_authenticated(self):
        self.client.login(username="mod_viewer", password=self.password)

        response = self.client.get(reverse("core:notifications"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Notifications Center")

        response = self.client.get(reverse("accounts:profile"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "User Profile")


class CityManagementTests(TestCase):
    """
    Tests for municipal city creation, updates, status toggling, and RBAC.
    """

    def setUp(self):
        self.password = "CityAdminPass1!"
        self.admin = User.objects.create_superuser(
            username="city_admin",
            email="city_admin@urbanverse.local",
            password=self.password,
            role=User.Role.ADMIN,
        )
        self.planner = User.objects.create_user(
            username="city_planner",
            email="city_planner@urbanverse.local",
            password=self.password,
            role=User.Role.PLANNER,
        )
        from decimal import Decimal
        from core.models import City
        self.city = City.objects.create(
            name="Bengaluru Smart Zone",
            state="Karnataka",
            country="India",
            population=12000000,
            geographic_area=Decimal("741.00"),
        )

    def test_non_admin_cannot_access_cities(self):
        self.client.login(username="city_planner", password=self.password)
        response = self.client.get(reverse("core:city_list"))
        self.assertEqual(response.status_code, 403)

    def test_admin_can_list_and_search_cities(self):
        self.client.login(username="city_admin", password=self.password)
        response = self.client.get(reverse("core:city_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Bengaluru Smart Zone")

        # Search matching query
        response_search = self.client.get(reverse("core:city_list"), {"q": "Karnataka"})
        self.assertEqual(response_search.status_code, 200)
        self.assertContains(response_search, "Bengaluru Smart Zone")

    def test_admin_creates_city_and_audit_log_is_recorded(self):
        from core.models import City, AuditLog
        self.client.login(username="city_admin", password=self.password)
        payload = {
            "name": "Jaipur Heritage Tech City",
            "state": "Rajasthan",
            "country": "India",
            "population": 4000000,
            "geographic_area": "484.50",
            "development_status": "DEVELOPING",
            "is_active": True,
            "description": "Smart heritage corridor with IoT traffic control.",
        }
        response = self.client.post(reverse("core:city_create"), payload)
        self.assertEqual(response.status_code, 302)

        created_city = City.objects.get(name="Jaipur Heritage Tech City")
        self.assertEqual(created_city.state, "Rajasthan")
        self.assertEqual(created_city.created_by, self.admin)

        # Audit log verified
        self.assertTrue(
            AuditLog.objects.filter(
                action_type=AuditLog.ActionType.CITY_CREATE,
                record_id=str(created_city.id),
            ).exists()
        )

    def test_admin_toggles_city_status(self):
        self.client.login(username="city_admin", password=self.password)
        self.assertTrue(self.city.is_active)

        response = self.client.post(reverse("core:city_toggle_status", kwargs={"pk": self.city.pk}))
        self.assertEqual(response.status_code, 302)

        self.city.refresh_from_db()
        self.assertFalse(self.city.is_active)


class DepartmentManagementTests(TestCase):
    """
    Tests for department creation, member assignment, and RBAC.
    """

    def setUp(self):
        from decimal import Decimal
        from core.models import City, Department
        self.password = "DeptAdminPass1!"
        self.admin = User.objects.create_superuser(
            username="dept_admin",
            email="dept_admin@urbanverse.local",
            password=self.password,
            role=User.Role.ADMIN,
        )
        self.planner = User.objects.create_user(
            username="dept_member",
            email="member@urbanverse.local",
            password=self.password,
            role=User.Role.PLANNER,
        )
        self.city = City.objects.create(
            name="Chennai Metropolitan Zone",
            state="Tamil Nadu",
            country="India",
            population=9000000,
            geographic_area=Decimal("426.00"),
        )
        self.dept = Department.objects.create(
            name="Department of Urban Transport",
            code="TRANSPORT",
            city=self.city,
        )

    def test_non_admin_cannot_access_departments(self):
        self.client.login(username="dept_member", password=self.password)
        response = self.client.get(reverse("core:department_list"))
        self.assertEqual(response.status_code, 403)

    def test_admin_creates_department_and_code_sanitized(self):
        from core.models import Department, AuditLog
        self.client.login(username="dept_admin", password=self.password)
        payload = {
            "name": "Environmental Conservation Agency",
            "code": "env_conserv",  # Lowercase to test uppercase sanitization
            "city": self.city.id,
            "is_active": True,
            "description": "Urban green cover and emissions compliance.",
        }
        response = self.client.post(reverse("core:department_create"), payload)
        self.assertEqual(response.status_code, 302)

        created_dept = Department.objects.get(name="Environmental Conservation Agency")
        self.assertEqual(created_dept.code, "ENV_CONSERV")

        self.assertTrue(
            AuditLog.objects.filter(
                action_type=AuditLog.ActionType.DEPT_CREATE,
                record_id=str(created_dept.id),
            ).exists()
        )

    def test_admin_assigns_and_removes_personnel(self):
        from core.models import Notification
        self.client.login(username="dept_admin", password=self.password)
        url = reverse("core:department_assign_member", kwargs={"pk": self.dept.pk})

        # Assign member
        response = self.client.post(url, {"action": "add", "user": self.planner.id})
        self.assertEqual(response.status_code, 302)
        self.assertIn(self.planner, self.dept.members.all())

        # Verify notification sent to planner
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.planner,
                title="Department Assignment",
            ).exists()
        )

        # Remove member
        response_remove = self.client.post(url, {"action": "remove", "user": self.planner.id})
        self.assertEqual(response_remove.status_code, 302)
        self.assertNotIn(self.planner, self.dept.members.all())


class AuditLogAndNotificationTests(TestCase):
    """
    Tests for immutable audit log viewer and notification lifecycle.
    """

    def setUp(self):
        self.password = "AuditPass2026!"
        self.admin = User.objects.create_superuser(
            username="audit_admin",
            email="audit@urbanverse.local",
            password=self.password,
            role=User.Role.ADMIN,
        )
        self.viewer = User.objects.create_user(
            username="audit_viewer",
            email="viewer@urbanverse.local",
            password=self.password,
            role=User.Role.VIEWER,
        )

    def test_non_admin_cannot_access_audit_logs(self):
        self.client.login(username="audit_viewer", password=self.password)
        response = self.client.get(reverse("core:audit_log_list"))
        self.assertEqual(response.status_code, 403)

    def test_admin_views_audit_logs(self):
        from core.services import log_audit_action
        from core.models import AuditLog

        log_audit_action(
            action_type=AuditLog.ActionType.CONFIG_CHANGE,
            module="SECURITY",
            description="Rotated API encryption keys.",
            user=self.admin,
        )

        self.client.login(username="audit_admin", password=self.password)
        response = self.client.get(reverse("core:audit_log_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Rotated API encryption keys.")

    def test_notification_mark_read_and_mark_all_read(self):
        from core.models import Notification
        from core.services import create_notification

        n1 = create_notification(self.viewer, "Notice 1", "Message 1")
        n2 = create_notification(self.viewer, "Notice 2", "Message 2")

        self.client.login(username="audit_viewer", password=self.password)

        # Mark single notification as read
        self.client.post(reverse("core:notification_mark_read"), {"notification_id": n1.id})
        n1.refresh_from_db()
        self.assertTrue(n1.is_read)
        n2.refresh_from_db()
        self.assertFalse(n2.is_read)

        # Mark all as read
        self.client.post(reverse("core:notification_mark_read"), {"mark_all": "true"})
        n2.refresh_from_db()
        self.assertTrue(n2.is_read)

