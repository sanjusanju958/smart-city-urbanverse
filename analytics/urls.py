"""
UrbanVerse - Analytics URL Configuration
Phase 6 & 7: Urban Analytics, Visualizations, Sustainability Analytics, and Public Analytics Portal.
"""

from django.urls import path
from . import views

app_name = "analytics"

urlpatterns = [
    # Analyst Views (Phase 6)
    path("", views.urban_analytics_view, name="urban_analytics"),
    path("visualization/", views.visualization_view, name="visualization"),
    path("sustainability/", views.sustainability_analytics_view, name="sustainability_analytics"),

    # Publication controls (analyst)
    path("runs/<int:pk>/toggle-publish/", views.toggle_run_publish_view, name="toggle_run_publish"),
    path("insights/<int:pk>/toggle-publish/", views.toggle_insight_publish_view, name="toggle_insight_publish"),

    # Public Viewer Analytics (Phase 7)
    path("viewer/", views.viewer_analytics_view, name="viewer_analytics"),
]

