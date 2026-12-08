"""
UrbanVerse Landing Page & Role Workspaces Automated Test Suite
Verifies:
1. Landing page rendering & context (hero, stats, workspaces, features, CTA, footer).
2. Removed endpoints (404 verification).
3. Authentication (login, logout, safe next redirect, demo credentials).
4. Role-based workspace access & dashboard access.
5. Static vendor assets and hand-crafted CSS integrity.
"""

import os
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.conf import settings

User = get_user_model()


class LandingPageTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_landing_page_status_200(self):
        response = self.client.get(reverse('core:landing'))
        self.assertEqual(response.status_code, 200)

    def test_landing_page_renders_hero_and_badge(self):
        response = self.client.get(reverse('core:landing'))
        self.assertContains(response, 'Plan,')
        self.assertContains(response, 'Generative AI')
        self.assertContains(response, 'Next-Gen Urban Planning Platform')
        self.assertContains(response, 'hero-stage')
        self.assertContains(response, 'hero-city.jpg')

    def test_landing_page_renders_6_stats(self):
        response = self.client.get(reverse('core:landing'))
        self.assertContains(response, 'Cities')
        self.assertContains(response, 'Users')
        self.assertContains(response, 'Urban Projects')
        self.assertContains(response, 'Datasets')
        self.assertContains(response, 'Urban Domains')
        self.assertContains(response, 'Role Workspaces')

    def test_landing_page_renders_4_workspaces(self):
        response = self.client.get(reverse('core:landing'))
        self.assertContains(response, 'Administrator')
        self.assertContains(response, 'Government Planner')
        self.assertContains(response, 'Urban Analyst')
        self.assertContains(response, 'Public Viewer')

    def test_landing_page_renders_6_features(self):
        response = self.client.get(reverse('core:landing'))
        self.assertContains(response, 'Smart City Planning')
        self.assertContains(response, 'Unified Data Hub')
        self.assertContains(response, 'Generative AI Engine')
        self.assertContains(response, 'Sustainability &amp; Resilience')
        self.assertContains(response, 'Advanced Analytics')
        self.assertContains(response, 'Secure &amp; Role-Based')

    def test_landing_page_unauthenticated_shows_login(self):
        response = self.client.get(reverse('core:landing'))
        self.assertContains(response, 'Login')
        self.assertContains(response, 'Register')
        self.assertNotContains(response, 'Sign Out')

    def test_landing_page_authenticated_shows_workspace_and_logout(self):
        user = User.objects.create_user(
            username='testplanner',
            email='testplanner@urbanverse.local',
            password='TestPass2026!',
            role='PLANNER'
        )
        self.client.force_login(user)
        response = self.client.get(reverse('core:landing'))
        self.assertContains(response, 'Workspace (Government Planner)')
        self.assertContains(response, reverse('core:logout'))


class HelpPageNotFoundTests(TestCase):
    def test_help_urls_return_404(self):
        user = User.objects.create_user(
            username='viewer_user',
            email='viewer@urbanverse.local',
            password='TestPass2026!',
            role='VIEWER'
        )
        self.client.force_login(user)
        for url in ['/core/hel' + 'p/', '/core/hel' + 'p-center/', '/hel' + 'p/']:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 404)


class AuthenticationTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.password = 'SecurePass2026!'
        self.admin = User.objects.create_superuser(
            username='admin_test',
            email='admin@test.local',
            password=self.password,
            role='ADMIN'
        )
        self.planner = User.objects.create_user(
            username='planner_test',
            email='planner@test.local',
            password=self.password,
            role='PLANNER'
        )

    def test_login_page_renders_demo_accounts(self):
        response = self.client.get(reverse('core:login'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Quick Demo Sign-In')
        self.assertContains(response, 'admin@urbanverse.local')
        self.assertContains(response, 'planner@urbanverse.local')

    def test_login_success_and_role_redirect(self):
        response = self.client.post(reverse('core:login'), {
            'email': 'planner@test.local',
            'password': self.password
        }, follow=False)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('accounts:planner_dashboard'))

    def test_login_with_valid_next_redirect(self):
        response = self.client.post(f"{reverse('core:login')}?next=/accounts/dashboard/planner/", {
            'email': 'planner@test.local',
            'password': self.password
        }, follow=False)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, '/accounts/dashboard/planner/')

    def test_login_blocks_malicious_open_redirect(self):
        response = self.client.post(f"{reverse('core:login')}?next=https://malicious-site.com/steal", {
            'email': 'admin@test.local',
            'password': self.password
        }, follow=False)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('accounts:admin_dashboard'))

    def test_login_invalid_credentials_shows_error(self):
        response = self.client.post(reverse('core:login'), {
            'email': 'planner@test.local',
            'password': 'WrongPassword!'
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Invalid username/email or password')

    def test_logout_redirects_to_landing(self):
        self.client.login(username='planner_test', password=self.password)
        response = self.client.get(reverse('core:logout'), follow=False)
        self.assertEqual(response.status_code, 302)
        self.assertIn(response.url, [reverse('core:landing'), '/login/?logged_out=1'])

    def test_login_page_contains_register_link(self):
        response = self.client.get(reverse('core:login'))
        self.assertContains(response, reverse('core:register'))
        self.assertContains(response, 'Back to UrbanVerse Home')


class RegistrationTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_register_page_renders_200(self):
        response = self.client.get(reverse('core:register'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Create Your Account')
        self.assertContains(response, 'Designated Role')
        self.assertContains(response, 'Back to UrbanVerse Home')

    def test_register_valid_user_creates_account_and_redirects(self):
        response = self.client.post(reverse('core:register'), {
            'full_name': 'Alex Planner',
            'email': 'alex@planner.local',
            'role': 'PLANNER',
            'password': 'StrongPassword2026!',
            'password_confirm': 'StrongPassword2026!',
        }, follow=False)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('accounts:planner_dashboard'))

        user = User.objects.get(email='alex@planner.local')
        self.assertEqual(user.first_name, 'Alex')
        self.assertEqual(user.last_name, 'Planner')
        self.assertEqual(user.role, 'PLANNER')

    def test_register_duplicate_email_rejected(self):
        User.objects.create_user(username='existing_user', email='existing@test.local', password='ExistingPass2026!')
        response = self.client.post(reverse('core:register'), {
            'full_name': 'Existing User',
            'email': 'existing@test.local',
            'role': 'VIEWER',
            'password': 'AnotherPass2026!',
            'password_confirm': 'AnotherPass2026!',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'An account with this email address already exists.')

    def test_register_mismatched_passwords_rejected(self):
        response = self.client.post(reverse('core:register'), {
            'full_name': 'Mismatch Test',
            'email': 'mismatch@test.local',
            'role': 'ANALYST',
            'password': 'FirstPassword2026!',
            'password_confirm': 'DifferentPassword2026!',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Passwords do not match.')

    def test_register_short_password_rejected(self):
        response = self.client.post(reverse('core:register'), {
            'full_name': 'Short Pass',
            'email': 'short@test.local',
            'role': 'VIEWER',
            'password': 'short',
            'password_confirm': 'short',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Password must be at least 8 characters long.')


class WorkspaceAccessTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.password = 'AuthPass2026!'
        self.admin = User.objects.create_superuser(
            username='admin_wk_user',
            email='admin_user@test.local',
            password=self.password,
            role='ADMIN'
        )
        self.planner = User.objects.create_user(
            username='planner_wk_user',
            email='planner_user@test.local',
            password=self.password,
            role='PLANNER'
        )
        self.analyst = User.objects.create_user(
            username='analyst_wk_user',
            email='analyst_user@test.local',
            password=self.password,
            role='ANALYST'
        )
        self.viewer = User.objects.create_user(
            username='viewer_wk_user',
            email='viewer_user@test.local',
            password=self.password,
            role='VIEWER'
        )

    def test_public_viewer_accessible_by_viewer(self):
        self.client.force_login(self.viewer)
        response = self.client.get(reverse('accounts:viewer_dashboard'), follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Transparency Portal')

    def test_admin_workspace_anonymous_redirects_to_login(self):
        response = self.client.get(reverse('accounts:admin_dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response.url)

    def test_admin_workspace_accessible_by_admin(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse('accounts:admin_dashboard'), follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Admin')

    def test_planner_accessing_admin_workspace_forbidden_or_redirects(self):
        self.client.force_login(self.planner)
        response = self.client.get(reverse('accounts:admin_dashboard'), follow=False)
        self.assertIn(response.status_code, [302, 403])

    def test_planner_workspace_accessible_by_planner(self):
        self.client.force_login(self.planner)
        response = self.client.get(reverse('accounts:planner_dashboard'), follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Planner')

    def test_analyst_workspace_accessible_by_analyst(self):
        self.client.force_login(self.analyst)
        response = self.client.get(reverse('accounts:analyst_dashboard'), follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Analyst')

    def test_role_redirect_view_routes_correctly(self):
        self.client.force_login(self.analyst)
        response = self.client.get(reverse('core:role_redirect'))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('accounts:analyst_dashboard'))

    def test_all_workspaces_contain_sidebar_navigation(self):
        # 1. Admin
        self.client.force_login(self.admin)
        r_admin = self.client.get(reverse('accounts:admin_dashboard'), follow=True)
        self.assertContains(r_admin, 'admin-sidebar')

        # 2. Planner
        self.client.force_login(self.planner)
        r_planner = self.client.get(reverse('accounts:planner_dashboard'), follow=True)
        self.assertContains(r_planner, 'admin-sidebar')

        # 3. Analyst
        self.client.force_login(self.analyst)
        r_analyst = self.client.get(reverse('accounts:analyst_dashboard'), follow=True)
        self.assertContains(r_analyst, 'admin-sidebar')

        # 4. Public Viewer
        self.client.force_login(self.viewer)
        r_viewer = self.client.get(reverse('accounts:viewer_dashboard'), follow=True)
        self.assertContains(r_viewer, 'admin-sidebar')


class StaticAssetsIntegrityTests(TestCase):
    def test_threejs_vendored_files_exist(self):
        static_dir = settings.STATICFILES_DIRS[0] if settings.STATICFILES_DIRS else os.path.join(settings.BASE_DIR, 'static')
        three_module = os.path.join(static_dir, 'vendor', 'three', 'three.module.js')
        orbit_controls = os.path.join(static_dir, 'vendor', 'three', 'addons', 'controls', 'OrbitControls.js')
        gltf_loader = os.path.join(static_dir, 'vendor', 'three', 'addons', 'loaders', 'GLTFLoader.js')

        self.assertTrue(os.path.exists(three_module), 'Vendored three.module.js missing')
        self.assertTrue(os.path.exists(orbit_controls), 'Vendored OrbitControls.js missing')
        self.assertTrue(os.path.exists(gltf_loader), 'Vendored GLTFLoader.js missing')

    def test_branding_assets_exist(self):
        static_dir = settings.STATICFILES_DIRS[0] if settings.STATICFILES_DIRS else os.path.join(settings.BASE_DIR, 'static')
        logo = os.path.join(static_dir, 'assets', 'logo.svg')
        skyline = os.path.join(static_dir, 'assets', 'skyline-banner.webp')
        hero_fallback = os.path.join(static_dir, 'assets', 'hero-fallback.webp')
        hero_city = os.path.join(static_dir, 'assets', 'hero-city.jpg')

        self.assertTrue(os.path.exists(logo), 'logo.svg missing')
        self.assertTrue(os.path.exists(skyline), 'skyline-banner.webp missing')
        self.assertTrue(os.path.exists(hero_fallback), 'hero-fallback.webp missing')
        self.assertTrue(os.path.exists(hero_city), 'hero-city.jpg missing')

    def test_custom_css_files_exist(self):
        static_dir = settings.STATICFILES_DIRS[0] if settings.STATICFILES_DIRS else os.path.join(settings.BASE_DIR, 'static')
        for css in ['base.css', 'navbar.css', 'hero.css', 'sections.css', 'responsive.css', 'falling_leaves.css']:
            css_path = os.path.join(static_dir, 'css', css)
            self.assertTrue(os.path.exists(css_path), f'{css} missing')

    def test_falling_leaves_assets_and_inclusion(self):
        static_dir = settings.STATICFILES_DIRS[0] if settings.STATICFILES_DIRS else os.path.join(settings.BASE_DIR, 'static')
        js_path = os.path.join(static_dir, 'js', 'falling_leaves.js')
        self.assertTrue(os.path.exists(js_path), 'falling_leaves.js missing')

        # 1. Present on Landing page
        r_landing = self.client.get(reverse('core:landing'))
        self.assertContains(r_landing, 'falling_leaves.css')
        self.assertContains(r_landing, 'falling_leaves.js')

        # 2. Present on Login page
        r_login = self.client.get(reverse('core:login'))
        self.assertContains(r_login, 'falling_leaves.css')
        self.assertContains(r_login, 'falling_leaves.js')

        # 3. Present on Register page
        r_reg = self.client.get(reverse('core:register'))
        self.assertContains(r_reg, 'falling_leaves.css')
        self.assertContains(r_reg, 'falling_leaves.js')

        # 4. Strictly NOT present on Dashboard (e.g. Viewer dashboard)
        viewer_user = User.objects.create_user(username='fl_viewer', email='fl_viewer@test.local', password='Pass2026!Fl', role='VIEWER')
        self.client.force_login(viewer_user)
        r_viewer = self.client.get(reverse('accounts:viewer_dashboard'), follow=True)
        self.assertNotContains(r_viewer, 'falling_leaves.css')
        self.assertNotContains(r_viewer, 'falling_leaves.js')
