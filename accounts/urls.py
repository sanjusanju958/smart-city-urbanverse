"""
UrbanVerse - Accounts URL Configuration
Phase 2: Authentication, Password Management, User Administration, and Role Dashboards.
"""

from django.urls import path, reverse_lazy
from django.contrib.auth import views as auth_views
from . import views

app_name = "accounts"

urlpatterns = [
    # Authentication & Session Endpoints
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("redirect/", views.role_redirect_view, name="role_redirect"),
    path("access-denied/", views.access_denied_view, name="access_denied"),
    path("profile/", views.profile_view, name="profile"),
    path("profile/edit/", views.profile_edit_view, name="profile_edit"),

    # Role Dashboard Placeholders
    path("dashboard/admin/", views.admin_dashboard_view, name="admin_dashboard"),
    path("dashboard/planner/", views.planner_dashboard_view, name="planner_dashboard"),
    path("dashboard/analyst/", views.analyst_dashboard_view, name="analyst_dashboard"),
    path("dashboard/viewer/", views.viewer_dashboard_view, name="viewer_dashboard"),

    # User Management (Admin only)
    path("users/", views.user_list_view, name="user_list"),
    path("users/create/", views.user_create_view, name="user_create"),
    path("users/<int:user_id>/edit/", views.user_edit_view, name="user_edit"),
    path("users/<int:user_id>/toggle-status/", views.user_toggle_status_view, name="user_toggle_status"),

    # Self-Service Password Management
    path("password-change/", views.password_change_view, name="password_change"),
    path("password-change/done/", views.password_change_done_view, name="password_change_done"),

    # Self-Service Password Reset (Console/Environment Backend)
    path(
        "password-reset/",
        auth_views.PasswordResetView.as_view(
            template_name="accounts/password_reset.html",
            email_template_name="accounts/password_reset_email.html",
            subject_template_name="accounts/password_reset_subject.txt",
            success_url=reverse_lazy("accounts:password_reset_done"),
        ),
        name="password_reset",
    ),
    path(
        "password-reset/done/",
        auth_views.PasswordResetDoneView.as_view(
            template_name="accounts/password_reset_done.html",
        ),
        name="password_reset_done",
    ),
    path(
        "reset/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="accounts/password_reset_confirm.html",
            success_url=reverse_lazy("accounts:password_reset_complete"),
        ),
        name="password_reset_confirm",
    ),
    path(
        "reset/done/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="accounts/password_reset_complete.html",
        ),
        name="password_reset_complete",
    ),
]

