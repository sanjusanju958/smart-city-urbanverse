"""
URLs for UrbanVerse Role Workspaces.
"""

from django.urls import path
from . import views

app_name = "workspaces"

urlpatterns = [
    path("admin/", views.admin_workspace_view, name="admin"),
    path("planner/", views.planner_workspace_view, name="planner"),
    path("analyst/", views.analyst_workspace_view, name="analyst"),
    path("viewer/", views.viewer_workspace_view, name="viewer"),
]

