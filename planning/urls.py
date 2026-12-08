"""
UrbanVerse - Planning URL Configuration
Phase 4 & Phase 5: Admin Project Overview, Approval Workflow, City Planning,
My Projects, All Projects, Infrastructure Planning, and Sustainability.
"""

from django.urls import path
from . import views

app_name = "planning"

urlpatterns = [
    # --------------------------------------------------------------------------
    # Admin Project Overview & Review Workflow (Phase 4)
    # --------------------------------------------------------------------------
    path("admin/projects/", views.admin_project_list_view, name="admin_project_list"),
    path("admin/projects/create/", views.admin_project_create_view, name="admin_project_create"),
    path("admin/projects/<int:pk>/", views.admin_project_detail_view, name="admin_project_detail"),
    path("admin/projects/<int:pk>/edit/", views.admin_project_edit_view, name="admin_project_edit"),
    path("admin/projects/<int:pk>/review/", views.admin_project_review_view, name="admin_project_review"),
    path("admin/projects/<int:pk>/milestones/add/", views.admin_milestone_add_view, name="admin_milestone_add"),
    path("admin/projects/<int:project_pk>/milestones/<int:milestone_pk>/toggle/", views.admin_milestone_toggle_view, name="admin_milestone_toggle"),

    # --------------------------------------------------------------------------
    # Government Planner Modules (Phase 5)
    # --------------------------------------------------------------------------
    # 1. City Planning
    path("city-planning/", views.planner_city_planning_view, name="planner_city_planning"),
    path("proposals/create/", views.planner_city_proposal_create_view, name="planner_city_proposal_create"),
    path("proposals/new/", views.planner_city_proposal_create_view, name="planner_proposal_create"),

    # 2. My Projects
    path("my-projects/", views.planner_my_projects_view, name="planner_my_projects"),
    path("my-projects/<int:pk>/", views.planner_project_detail_view, name="planner_project_detail"),
    path("my-projects/<int:pk>/edit/", views.planner_project_edit_view, name="planner_project_edit"),
    path("my-projects/<int:pk>/resubmit/", views.planner_project_resubmit_view, name="planner_project_resubmit"),
    path("projects/<int:project_pk>/milestones/<int:milestone_pk>/edit/", views.milestone_edit_view, name="milestone_edit"),
    path("projects/<int:project_pk>/milestones/<int:milestone_pk>/delete/", views.milestone_delete_view, name="milestone_delete"),
    path("my-projects/<int:pk>/milestones/add/", views.planner_milestone_add_view, name="planner_milestone_add"),
    path("my-projects/<int:project_pk>/milestones/<int:milestone_pk>/toggle/", views.planner_milestone_toggle_view, name="planner_milestone_toggle"),

    # 3. All Projects
    path("all-projects/", views.planner_all_projects_view, name="planner_all_projects"),

    # 4. Infrastructure Planning
    path("infrastructure/", views.planner_infrastructure_view, name="planner_infrastructure"),
    path("infrastructure/create/", views.planner_infrastructure_create_view, name="planner_infrastructure_create"),
    path("infrastructure/<int:pk>/", views.planner_infrastructure_detail_view, name="planner_infrastructure_detail"),
    path("infrastructure/<int:pk>/edit/", views.planner_infrastructure_edit_view, name="planner_infrastructure_edit"),
    path("infrastructure/<int:pk>/status/", views.admin_infrastructure_status_view, name="admin_infrastructure_status"),

    # 5. Sustainability
    path("sustainability/", views.planner_sustainability_view, name="planner_sustainability"),
    path("sustainability/create/", views.planner_sustainability_create_view, name="planner_sustainability_create"),
    path("sustainability/<int:pk>/", views.planner_sustainability_detail_view, name="planner_sustainability_detail"),
    path("sustainability/<int:pk>/edit/", views.planner_sustainability_edit_view, name="planner_sustainability_edit"),
    path("sustainability/<int:pk>/status/", views.sustainability_status_update_view, name="sustainability_status_update"),

    # --------------------------------------------------------------------------
    # Public Viewer Module (Phase 7)
    # --------------------------------------------------------------------------
    path("viewer/projects/", views.viewer_project_list_view, name="viewer_project_list"),
    path("viewer/projects/<int:pk>/", views.viewer_project_detail_view, name="viewer_project_detail"),
    path("viewer/sustainability/", views.viewer_sustainability_view, name="viewer_sustainability"),
]
