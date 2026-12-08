"""
UrbanVerse - Reports URL Configuration
Phase 4: Admin Reporting Dashboard & CSV Data Export.
Phase 5: Planner Reports & CSV Data Export.
Phase 6: Analyst Reports & CSV Data Export.
Phase 7: Viewer Public Reports & Downloads.
"""

from django.urls import path
from . import views

app_name = "reports"

urlpatterns = [
    # Admin Reports (Phase 4)
    path("admin/", views.admin_reports_dashboard_view, name="admin_reports"),
    path("admin/export/csv/", views.admin_report_export_csv_view, name="admin_export_csv"),

    # Planner Reports (Phase 5)
    path("planner/", views.planner_reports_view, name="planner_reports"),
    path("planner/export/csv/", views.planner_reports_export_csv_view, name="planner_export_csv"),

    # Analyst Reports (Phase 6)
    path("analyst/", views.analyst_reports_view, name="analyst_reports"),
    path("analyst/export/csv/", views.analyst_reports_export_csv_view, name="analyst_export_csv"),
    path("analyst/reports/export/csv/", views.analyst_reports_export_csv_view, name="analyst_reports_export_csv"),

    # Report Publishing Workflow (Admin & Analyst)
    path("publish/", views.published_report_create_view, name="published_report_create"),
    path("published/", views.published_reports_manage_view, name="published_reports_manage"),
    path("published/<int:pk>/toggle/", views.published_report_toggle_visibility_view, name="published_report_toggle"),
    path("published/<int:pk>/delete/", views.published_report_delete_view, name="published_report_delete"),
    path("published/<int:pk>/download/", views.published_report_download_view, name="published_report_download"),

    # Public Viewer Reports (Phase 7)
    path("viewer/", views.viewer_reports_view, name="viewer_reports"),
    path("viewer/reports/<int:pk>/download/", views.viewer_report_download_view, name="viewer_report_download"),
]
