"""
Workspace views for UrbanVerse roles:
Redirects directly to the dedicated module dashboards:
- Administrator Workspace -> /dashboard/admin/ (accounts:admin_dashboard)
- Government Planner Workspace -> /dashboard/planner/ (accounts:planner_dashboard)
- Urban Analyst Workspace -> /dashboard/analyst/ (accounts:analyst_dashboard)
- Public Viewer Workspace -> /dashboard/viewer/ (accounts:viewer_dashboard)
"""

from django.shortcuts import redirect
from django.contrib.auth import get_user_model

User = get_user_model()


def admin_workspace_view(request):
    """Redirects to the full Admin Dashboard."""
    return redirect("accounts:admin_dashboard")


def planner_workspace_view(request):
    """Redirects to the full Government Planner Dashboard."""
    return redirect("accounts:planner_dashboard")


def analyst_workspace_view(request):
    """Redirects to the full Urban Analyst Dashboard."""
    return redirect("accounts:analyst_dashboard")


def viewer_workspace_view(request):
    """Redirects to the full Public Viewer Dashboard."""
    return redirect("accounts:viewer_dashboard")
