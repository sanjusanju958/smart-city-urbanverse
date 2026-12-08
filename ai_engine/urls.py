"""
UrbanVerse - AI Engine URL Configuration
Phase 4: Admin AI Telemetry & Monitoring Dashboard.
Phase 5: Planner AI Assistant Preparation Workbench.
Phase 6 & 7: Analyst AI Data Insights & Viewer Public AI Recommendations.
"""

from django.urls import path
from . import views

app_name = "ai_engine"

urlpatterns = [
    # Admin Monitoring & Key Management (Phase 4 & 8)
    path("admin/monitoring/", views.admin_ai_monitoring_view, name="admin_monitoring"),
    path("admin/api-key/update/", views.admin_update_api_key_view, name="admin_update_api_key"),
    path("admin/api-key/test/", views.admin_test_api_key_view, name="admin_test_api_key"),

    # Planner AI Assistant (Phase 5)
    path("planner/assistant/", views.planner_ai_assistant_view, name="planner_ai_assistant"),
    path("planner/workbench/", views.planner_ai_assistant_view, name="planner_assistant"),

    # Analyst AI Insights (Phase 6)
    path("analyst/insights/", views.analyst_ai_insights_view, name="analyst_ai_insights"),

    # Public Viewer AI Recommendations (Phase 7)
    path("viewer/recommendations/", views.viewer_recommendations_view, name="viewer_recommendations"),
]
