"""
UrbanVerse - Core URL Configuration
Landing page, Authentication, Municipal Cities, Departments, System Audit Logs,
In-App Notifications, and Shell Endpoints.
"""

from django.urls import path
from . import views

app_name = "core"

urlpatterns = [
    # Landing Page & Common Endpoints
    path("", views.home_view, name="landing"),
    path("home/", views.home_view, name="home"),
    path("login/", views.login_view, name="login"),
    path("register/", views.register_view, name="register"),
    path("logout/", views.logout_view, name="logout"),
    path("redirect/", views.role_redirect_view, name="role_redirect"),

    # Notifications Center
    path("notifications/", views.notifications_view, name="notifications"),
    path("notifications/mark-read/", views.notification_mark_read_view, name="notification_mark_read"),

    # Cities Management (Admin)
    path("cities/", views.city_list_view, name="city_list"),
    path("cities/create/", views.city_create_view, name="city_create"),
    path("cities/<int:pk>/", views.city_detail_view, name="city_detail"),
    path("cities/<int:pk>/edit/", views.city_edit_view, name="city_edit"),
    path("cities/<int:pk>/toggle-status/", views.city_toggle_status_view, name="city_toggle_status"),

    # Department Management (Admin)
    path("departments/", views.department_list_view, name="department_list"),
    path("departments/create/", views.department_create_view, name="department_create"),
    path("departments/<int:pk>/", views.department_detail_view, name="department_detail"),
    path("departments/<int:pk>/edit/", views.department_edit_view, name="department_edit"),
    path("departments/<int:pk>/toggle-status/", views.department_toggle_status_view, name="department_toggle_status"),
    path("departments/<int:pk>/assign-member/", views.department_assign_member_view, name="department_assign_member"),

    # Audit Logs (Admin)
    path("audit-logs/", views.audit_log_list_view, name="audit_log_list"),

    # Sub-Role Module Placeholders (Legacy Phase 3 Support)
    path("modules/<str:role_slug>/<str:module_slug>/", views.module_placeholder_view, name="module_placeholder"),
]
