"""
URL configuration for UrbanVerse project.

Phase 1 & Phase 2 Root URL Dispatcher with Phase 4 Administrative Modules
and High-Definition Landing Page.
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from core import views as core_views
from accounts import views as account_views

urlpatterns = [
    # High-Definition 3D Landing Page with Falling Leaves
    path("", core_views.home_view, name="home"),
    path("home/", core_views.home_view, name="landing_home"),
    path("admin/", admin.site.urls),
    path("health/", core_views.health_check, name="health_check"),

    # Direct Role Dashboard URLs (Requirement 12)
    path("dashboard/admin/", account_views.admin_dashboard_view, name="root_admin_dashboard"),
    path("dashboard/planner/", account_views.planner_dashboard_view, name="root_planner_dashboard"),
    path("dashboard/analyst/", account_views.analyst_dashboard_view, name="root_analyst_dashboard"),
    path("dashboard/viewer/", account_views.viewer_dashboard_view, name="root_viewer_dashboard"),

    # Workspace Aliases (Routing directly to dedicated module dashboards)
    path("workspace/admin/", account_views.admin_dashboard_view, name="workspace_admin"),
    path("workspace/planner/", account_views.planner_dashboard_view, name="workspace_planner"),
    path("workspace/analyst/", account_views.analyst_dashboard_view, name="workspace_analyst"),
    path("workspace/viewer/", account_views.viewer_dashboard_view, name="workspace_viewer"),

    # Direct Authentication Shortcuts
    path("login/", core_views.login_view, name="root_login"),
    path("register/", core_views.register_view, name="root_register"),
    path("logout/", core_views.logout_view, name="root_logout"),

    # Common Topbar Direct URLs
    path("notifications/", core_views.notifications_view, name="notifications"),

    # Accounts & Authentication Modular Namespace
    path("accounts/", include("accounts.urls", namespace="accounts")),

    # Core Application Namespace (Cities, Departments, Audit Logs)
    path("core/", include("core.urls", namespace="core")),

    # Planning Application Namespace (Projects & Lifecycles)
    path("planning/", include("planning.urls", namespace="planning")),

    # DataHub Application Namespace (Datasets & Validation)
    path("datahub/", include("datahub.urls", namespace="datahub")),

    # Analytics Application Namespace (Urban Analytics & Visualizations)
    path("analytics/", include("analytics.urls", namespace="analytics")),

    # AI Engine Namespace (Telemetry & Monitoring)
    path("ai-engine/", include("ai_engine.urls", namespace="ai_engine")),

    # Reports Namespace (Reporting & Exports)
    path("reports/", include("reports.urls", namespace="reports")),
]

from django.views.static import serve
from django.urls import re_path

# Serve static and media files in development mode
if settings.DEBUG:
    urlpatterns += [
        re_path(r"^static/(?P<path>.*)$", serve, {"document_root": settings.STATICFILES_DIRS[0]}),
        re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
    ]
