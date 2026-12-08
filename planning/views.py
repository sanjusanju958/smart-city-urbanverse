"""
UrbanVerse - Planning Views
Phase 4: Admin Project Overview, Lifecycle Workflow, Approval Management, and Milestones.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponseNotAllowed
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, Count, Sum
from django.utils import timezone
from django.db import transaction

from accounts.permissions import admin_required, planner_required, viewer_required, render_access_denied
from accounts.models import User
from core.models import City, Department, AuditLog, Notification
from core.services import log_audit_action, create_notification
from .models import (
    Project,
    ProjectHistory,
    ProjectMilestone,
    InfrastructureProposal,
    SustainabilityInitiative,
)
from .forms import (
    ProjectForm,
    ProjectReviewDecisionForm,
    ProjectMilestoneForm,
    CityPlanningProposalForm,
    PlannerProjectEditForm,
    InfrastructureProposalForm,
    SustainabilityInitiativeForm,
)


TAB_STATUS_MAP = {
    "pending": [Project.Status.PENDING_REVIEW],
    "approved": [Project.Status.APPROVED],
    "in_progress": [Project.Status.IN_PROGRESS],
    "completed": [Project.Status.COMPLETED],
    "rejected_on_hold": [Project.Status.REJECTED, Project.Status.ON_HOLD],
}


@admin_required
def admin_project_list_view(request):
    """
    Consolidated Admin Project Overview supporting 7 tab views, multi-attribute filtering,
    and search across all municipal projects.
    """
    active_tab = request.GET.get("tab", "all").strip().lower()
    search_query = request.GET.get("q", "").strip()
    city_filter = request.GET.get("city", "").strip()
    department_filter = request.GET.get("department", "").strip()
    category_filter = request.GET.get("category", "").strip()
    priority_filter = request.GET.get("priority", "").strip()
    status_filter = request.GET.get("status", "").strip()

    qs = Project.objects.select_related("city", "department", "created_by", "approved_by").order_by("-created_at")

    # Tab status scoping
    if active_tab in TAB_STATUS_MAP:
        qs = qs.filter(status__in=TAB_STATUS_MAP[active_tab])
    elif status_filter:
        qs = qs.filter(status=status_filter)

    # Search filter
    if search_query:
        qs = qs.filter(
            Q(title__icontains=search_query)
            | Q(code__icontains=search_query)
            | Q(description__icontains=search_query)
            | Q(location__icontains=search_query)
        )

    # Dimensional filters
    if city_filter:
        qs = qs.filter(city_id=city_filter)
    if department_filter:
        qs = qs.filter(department_id=department_filter)
    if category_filter:
        qs = qs.filter(category=category_filter)
    if priority_filter:
        qs = qs.filter(priority=priority_filter)

    # Metrics for tab counters
    all_projects_base = Project.objects.all()
    tab_counts = {
        "all": all_projects_base.count(),
        "pending": all_projects_base.filter(status=Project.Status.PENDING_REVIEW).count(),
        "approved": all_projects_base.filter(status=Project.Status.APPROVED).count(),
        "in_progress": all_projects_base.filter(status=Project.Status.IN_PROGRESS).count(),
        "completed": all_projects_base.filter(status=Project.Status.COMPLETED).count(),
        "rejected_on_hold": all_projects_base.filter(status__in=[Project.Status.REJECTED, Project.Status.ON_HOLD]).count(),
    }

    paginator = Paginator(qs, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    cities = City.objects.filter(is_active=True).order_by("name")
    departments = Department.objects.filter(is_active=True).order_by("name")

    context = {
        "page_title": "Project Overview",
        "active_tab": active_tab,
        "projects": page_obj,
        "page_obj": page_obj,
        "tab_counts": tab_counts,
        "search_query": search_query,
        "city_filter": city_filter,
        "department_filter": department_filter,
        "category_filter": category_filter,
        "priority_filter": priority_filter,
        "status_filter": status_filter,
        "cities": cities,
        "departments": departments,
        "category_choices": Project.Category.choices,
        "priority_choices": Project.Priority.choices,
        "status_choices": Project.Status.choices,
        "total_count": qs.count(),
    }
    return render(request, "planning/admin_project_list.html", context)


@admin_required
def admin_project_create_view(request):
    """
    Allows Admin to initiate and register a municipal smart city planning project.
    """
    if request.method == "POST":
        form = ProjectForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                project = form.save(commit=False)
                project.created_by = request.user
                # Admin-created project starts directly in Approved or Pending Review depending on choice
                action_type = request.POST.get("action_type", "submit")
                if action_type == "approve_direct":
                    project.status = Project.Status.APPROVED
                    project.approved_by = request.user
                    project.approved_at = timezone.now()
                else:
                    project.status = Project.Status.PENDING_REVIEW

                project.save()

                ProjectHistory.objects.create(
                    project=project,
                    from_status="",
                    to_status=project.status,
                    action="CREATED",
                    changed_by=request.user,
                    comments="Project created via Administrative Console.",
                )

                log_audit_action(
                    action_type=AuditLog.ActionType.PROJECT_CREATE,
                    module="PLANNING",
                    description=f"Created project '{project.title}' ({project.code}) with status {project.status}.",
                    user=request.user,
                    record_id=project.id,
                    record_repr=str(project),
                    request=request,
                )

                messages.success(request, f"Project '{project.title}' created successfully ({project.code}).")
                return redirect("planning:admin_project_detail", pk=project.pk)
    else:
        form = ProjectForm()

    context = {
        "page_title": "Create Municipal Project",
        "form": form,
        "is_create": True,
    }
    return render(request, "planning/admin_project_form.html", context)


@admin_required
def admin_project_edit_view(request, pk):
    """
    Edits an existing project's planning specifications, budget, or timeline.
    """
    project = get_object_or_404(Project, pk=pk)

    if request.method == "POST":
        form = ProjectForm(request.POST, instance=project)
        if form.is_valid():
            with transaction.atomic():
                updated_proj = form.save()

                ProjectHistory.objects.create(
                    project=updated_proj,
                    from_status=updated_proj.status,
                    to_status=updated_proj.status,
                    action="EDITED",
                    changed_by=request.user,
                    comments="Project parameters updated by Administrator.",
                )

                log_audit_action(
                    action_type=AuditLog.ActionType.PROJECT_UPDATE,
                    module="PLANNING",
                    description=f"Updated details for project '{updated_proj.title}' ({updated_proj.code}).",
                    user=request.user,
                    record_id=updated_proj.id,
                    record_repr=str(updated_proj),
                    request=request,
                )

                messages.success(request, f"Project '{updated_proj.title}' updated successfully.")
                return redirect("planning:admin_project_detail", pk=updated_proj.pk)
    else:
        form = ProjectForm(instance=project)

    context = {
        "page_title": f"Edit Project: {project.title}",
        "project": project,
        "form": form,
        "is_create": False,
    }
    return render(request, "planning/admin_project_form.html", context)


@admin_required
def admin_project_detail_view(request, pk):
    """
    Displays full municipal project details, approval review interface,
    delivery milestones, and complete lifecycle audit history.
    """
    project = get_object_or_404(
        Project.objects.select_related("city", "department", "created_by", "approved_by", "lead_planner"),
        pk=pk,
    )

    milestones = project.milestones.all().order_by("order", "target_date")
    history = project.history.select_related("changed_by").order_by("-timestamp")
    review_form = ProjectReviewDecisionForm()
    milestone_form = ProjectMilestoneForm()

    context = {
        "page_title": f"Project: {project.title}",
        "project": project,
        "milestones": milestones,
        "history": history,
        "review_form": review_form,
        "milestone_form": milestone_form,
    }
    return render(request, "planning/admin_project_detail.html", context)


@admin_required
def admin_project_review_view(request, pk):
    """
    Processes administrative lifecycle review decisions:
    Approve, Reject (mandatory feedback), Request Changes, Place on Hold, or Resume.
    """
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])

    project = get_object_or_404(Project, pk=pk)
    form = ProjectReviewDecisionForm(request.POST)

    if not form.is_valid():
        error_msg = next(iter(form.errors.values()))[0] if form.errors else "Invalid review submission."
        messages.error(request, f"Review action failed: {error_msg}")
        return redirect("planning:admin_project_detail", pk=project.pk)

    decision = form.cleaned_data["decision"]
    comments = form.cleaned_data.get("comments", "").strip()
    old_status = project.status

    with transaction.atomic():
        if decision == ProjectReviewDecisionForm.Decision.APPROVE:
            project.status = Project.Status.APPROVED
            project.approved_by = request.user
            project.approved_at = timezone.now()
            action_code = "APPROVED"
            audit_action = AuditLog.ActionType.PROJECT_APPROVE
            msg_text = f"Project '{project.title}' has been officially APPROVED by administration."
            notif_type = Notification.NotificationType.SUCCESS

        elif decision == ProjectReviewDecisionForm.Decision.REJECT:
            project.status = Project.Status.REJECTED
            project.admin_feedback = comments
            action_code = "REJECTED"
            audit_action = AuditLog.ActionType.PROJECT_REJECT
            msg_text = f"Project '{project.title}' was REJECTED. Reason: {comments}"
            notif_type = Notification.NotificationType.DANGER

        elif decision == ProjectReviewDecisionForm.Decision.REQUEST_CHANGES:
            project.status = Project.Status.DRAFT
            project.admin_feedback = comments
            action_code = "CHANGES_REQUESTED"
            audit_action = AuditLog.ActionType.PROJECT_CHANGES
            msg_text = f"Administrative changes requested for '{project.title}'. Remarks: {comments}"
            notif_type = Notification.NotificationType.WARNING

        elif decision == ProjectReviewDecisionForm.Decision.HOLD:
            project.status = Project.Status.ON_HOLD
            project.admin_feedback = comments
            action_code = "PLACED_ON_HOLD"
            audit_action = AuditLog.ActionType.PROJECT_HOLD
            msg_text = f"Project '{project.title}' has been placed ON HOLD. Note: {comments}"
            notif_type = Notification.NotificationType.WARNING

        elif decision == ProjectReviewDecisionForm.Decision.RESUME:
            project.status = Project.Status.IN_PROGRESS
            action_code = "RESUMED"
            audit_action = AuditLog.ActionType.PROJECT_RESUME
            msg_text = f"Project '{project.title}' has resumed active progress."
            notif_type = Notification.NotificationType.INFO

        project.save()

        # Record immutable project history
        ProjectHistory.objects.create(
            project=project,
            from_status=old_status,
            to_status=project.status,
            action=action_code,
            changed_by=request.user,
            comments=comments or f"Administrative decision: {decision}",
        )

        # Record system audit trail
        log_audit_action(
            action_type=audit_action,
            module="PLANNING",
            description=f"Project '{project.title}' ({project.code}) transitioned from {old_status} to {project.status}. {comments}",
            user=request.user,
            record_id=project.id,
            record_repr=str(project),
            request=request,
        )

        # Notify project creator and lead planner
        notify_users = {project.created_by, project.lead_planner} - {None, request.user}
        for u in notify_users:
            create_notification(
                recipient=u,
                actor=request.user,
                title=f"Project Update: {project.title}",
                message=msg_text,
                notification_type=notif_type,
                link=f"/planning/admin/projects/{project.pk}/",
            )

    messages.success(request, f"Project review decision '{decision}' applied successfully.")
    return redirect("planning:admin_project_detail", pk=project.pk)


@admin_required
def admin_milestone_add_view(request, pk):
    """
    Adds a delivery milestone to an existing project.
    """
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])

    project = get_object_or_404(Project, pk=pk)
    form = ProjectMilestoneForm(request.POST)

    if form.is_valid():
        milestone = form.save(commit=False)
        milestone.project = project
        if milestone.is_completed:
            milestone.completed_at = timezone.now()
        milestone.save()

        messages.success(request, f"Milestone '{milestone.title}' added.")
    else:
        messages.error(request, "Failed to add milestone. Please verify form data.")

    return redirect("planning:admin_project_detail", pk=project.pk)


@admin_required
def admin_milestone_toggle_view(request, project_pk, milestone_pk):
    """
    Toggles completion state of a milestone.
    """
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])

    project = get_object_or_404(Project, pk=project_pk)
    milestone = get_object_or_404(ProjectMilestone, pk=milestone_pk, project=project)

    milestone.is_completed = not milestone.is_completed
    milestone.completed_at = timezone.now() if milestone.is_completed else None
    milestone.save(update_fields=["is_completed", "completed_at"])

    status_str = "completed" if milestone.is_completed else "marked pending"
    messages.success(request, f"Milestone '{milestone.title}' {status_str}.")
    return redirect("planning:admin_project_detail", pk=project.pk)


# ==============================================================================
# PHASE 5: GOVERNMENT PLANNER MODULE VIEWS
# ==============================================================================

# ------------------------------------------------------------------------------
# 1. City Planning Module
# ------------------------------------------------------------------------------

@planner_required
def planner_city_planning_view(request):
    """
    City Planning Workspace: View available jurisdictions, explore municipal
    master plans, and initiate targeted urban development proposals.
    """
    search_query = request.GET.get("q", "").strip()
    status_filter = request.GET.get("status", "").strip()

    cities_qs = City.objects.filter(is_active=True).annotate(
        projects_count=Count("projects", distinct=True),
        departments_count=Count("departments", distinct=True),
    ).order_by("name")

    if search_query:
        cities_qs = cities_qs.filter(
            Q(name__icontains=search_query)
            | Q(state__icontains=search_query)
            | Q(country__icontains=search_query)
        )

    if status_filter:
        cities_qs = cities_qs.filter(development_status=status_filter)

    paginator = Paginator(cities_qs, 9)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    # Recent proposals authored by this planner
    my_recent_proposals = Project.objects.filter(
        created_by=request.user
    ).select_related("city").order_by("-created_at")[:5]

    context = {
        "page_title": "City Planning & Master Plans",
        "cities": page_obj,
        "page_obj": page_obj,
        "search_query": search_query,
        "status_filter": status_filter,
        "status_choices": City.DevelopmentStatus.choices,
        "my_recent_proposals": my_recent_proposals,
    }
    return render(request, "planning/planner_city_planning.html", context)


@planner_required
def planner_city_proposal_create_view(request):
    """
    Form for Planners to author, draft, and submit City Development Proposals.
    """
    initial_city_id = request.GET.get("city")
    initial_data = {}
    if initial_city_id:
        initial_data["city"] = initial_city_id

    # Support prefill from AI Planning Workbench
    for param in ["title", "problem_statement", "description", "category", "location", "objectives", "proposed_strategies", "target_benefits"]:
        val = request.GET.get(param)
        if val:
            initial_data[param] = val

    if request.method == "POST":
        form = CityPlanningProposalForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                proposal = form.save(commit=False)
                proposal.created_by = request.user
                proposal.lead_planner = request.user

                action_type = request.POST.get("action_type", "draft")
                if action_type == "submit_review":
                    proposal.status = Project.Status.PENDING_REVIEW
                    history_action = "SUBMITTED"
                    history_note = "Proposal submitted for formal administrative review."
                    msg_text = f"Proposal '{proposal.title}' submitted for administrative review."
                else:
                    proposal.status = Project.Status.DRAFT
                    history_action = "DRAFT_SAVED"
                    history_note = "Proposal saved as private planner draft."
                    msg_text = f"Proposal draft '{proposal.title}' saved."

                proposal.save()

                ProjectHistory.objects.create(
                    project=proposal,
                    from_status="",
                    to_status=proposal.status,
                    action=history_action,
                    changed_by=request.user,
                    comments=history_note,
                )

                log_audit_action(
                    action_type=AuditLog.ActionType.PROJECT_CREATE,
                    module="PLANNING",
                    description=f"Planner '{request.user.username}' authored development proposal '{proposal.title}' ({proposal.code}, Status: {proposal.status}).",
                    user=request.user,
                    record_id=proposal.id,
                    record_repr=str(proposal),
                    request=request,
                )

                if action_type == "submit_review":
                    admin_users = User.objects.filter(role=User.Role.ADMIN, is_active=True)
                    for adm in admin_users:
                        create_notification(
                            recipient=adm,
                            actor=request.user,
                            title="New Project Proposal Submitted",
                            message=f"Planner {request.user.get_full_name() or request.user.username} submitted '{proposal.title}' for {proposal.city.name}.",
                            notification_type=Notification.NotificationType.INFO,
                            link=f"/planning/admin/projects/{proposal.pk}/",
                        )

                messages.success(request, msg_text)
                return redirect("planning:planner_my_projects")
    else:
        form = CityPlanningProposalForm(initial=initial_data)

    context = {
        "page_title": "Draft City Development Proposal",
        "form": form,
    }
    return render(request, "planning/planner_proposal_form.html", context)


# ------------------------------------------------------------------------------
# 2. My Projects Module
# ------------------------------------------------------------------------------

@planner_required
def planner_my_projects_view(request):
    """
    My Projects: Lists projects authored or managed by the authenticated Planner.
    Strictly isolates the planner's portfolio.
    """
    status_tab = request.GET.get("tab", "all").strip().lower()
    search_query = request.GET.get("q", "").strip()
    city_filter = request.GET.get("city", "").strip()
    category_filter = request.GET.get("category", "").strip()
    priority_filter = request.GET.get("priority", "").strip()

    base_qs = Project.objects.filter(
        Q(created_by=request.user) | Q(lead_planner=request.user)
    ).select_related("city", "department").order_by("-updated_at")

    qs = base_qs

    # Tab status scoping
    if status_tab in TAB_STATUS_MAP:
        qs = qs.filter(status__in=TAB_STATUS_MAP[status_tab])
    elif status_tab == "drafts":
        qs = qs.filter(status=Project.Status.DRAFT)
    elif status_tab == "rejected":
        qs = qs.filter(status=Project.Status.REJECTED)
    elif status_tab == "on_hold":
        qs = qs.filter(status=Project.Status.ON_HOLD)

    # Search filter
    if search_query:
        qs = qs.filter(
            Q(title__icontains=search_query)
            | Q(code__icontains=search_query)
            | Q(description__icontains=search_query)
            | Q(location__icontains=search_query)
        )

    # Dimensional filters
    if city_filter:
        qs = qs.filter(city_id=city_filter)
    if category_filter:
        qs = qs.filter(category=category_filter)
    if priority_filter:
        qs = qs.filter(priority=priority_filter)

    tab_counts = {
        "all": base_qs.count(),
        "drafts": base_qs.filter(status=Project.Status.DRAFT).count(),
        "pending": base_qs.filter(status=Project.Status.PENDING_REVIEW).count(),
        "approved": base_qs.filter(status=Project.Status.APPROVED).count(),
        "in_progress": base_qs.filter(status=Project.Status.IN_PROGRESS).count(),
        "completed": base_qs.filter(status=Project.Status.COMPLETED).count(),
        "rejected": base_qs.filter(status=Project.Status.REJECTED).count(),
        "on_hold": base_qs.filter(status=Project.Status.ON_HOLD).count(),
    }

    paginator = Paginator(qs, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    cities = City.objects.filter(is_active=True).order_by("name")

    context = {
        "page_title": "My Planning Projects",
        "projects": page_obj,
        "page_obj": page_obj,
        "status_tab": status_tab,
        "tab_counts": tab_counts,
        "search_query": search_query,
        "city_filter": city_filter,
        "category_filter": category_filter,
        "priority_filter": priority_filter,
        "cities": cities,
        "category_choices": Project.Category.choices,
        "priority_choices": Project.Priority.choices,
        "total_count": qs.count(),
    }
    return render(request, "planning/planner_my_projects.html", context)


@planner_required
def planner_project_detail_view(request, pk):
    """
    Project Detail for Planners: Displays project specifications, progress telemetry,
    delivery milestones, Admin remarks, and complete transition history.
    Protects private drafts of other Planners from cross-user exposure.
    """
    project = get_object_or_404(
        Project.objects.select_related("city", "department", "created_by", "approved_by", "lead_planner"),
        pk=pk,
    )

    # Security check: Private drafts belonging to other planners are strictly inaccessible
    is_owner = (project.created_by == request.user or project.lead_planner == request.user)
    is_admin = (request.user.role == User.Role.ADMIN)

    if project.status == Project.Status.DRAFT and not is_owner and not is_admin:
        return render_access_denied(request, message="Access Restricted: You cannot view private drafts belonging to another planner.")

    milestones = project.milestones.all().order_by("order", "target_date")
    history = project.history.select_related("changed_by").order_by("-timestamp")
    milestone_form = ProjectMilestoneForm()

    can_edit = is_owner or is_admin
    can_resubmit = is_owner and (project.status in (Project.Status.DRAFT, Project.Status.REJECTED))

    context = {
        "page_title": f"Project: {project.title}",
        "project": project,
        "milestones": milestones,
        "history": history,
        "milestone_form": milestone_form,
        "is_owner": is_owner,
        "can_edit": can_edit,
        "can_resubmit": can_resubmit,
    }
    return render(request, "planning/planner_project_detail.html", context)


@planner_required
def planner_project_edit_view(request, pk):
    """
    Allows a Planner to edit their own eligible projects:
    - Draft or Returned for Changes: Full edit and resubmit option.
    - Approved or In Progress: Update progress percentage and narrative scope.
    - Pending Review or Completed: Locked from modification.
    """
    project = get_object_or_404(Project, pk=pk)

    is_owner = (project.created_by == request.user or project.lead_planner == request.user)
    is_admin = (request.user.role == User.Role.ADMIN)

    if not is_owner and not is_admin:
        return render_access_denied(request, message="You do not have permission to modify this project.")

    if project.status in (Project.Status.PENDING_REVIEW, Project.Status.COMPLETED) and not is_admin:
        messages.warning(request, "This project cannot be modified while under administrative review or after completion.")
        return redirect("planning:planner_project_detail", pk=project.pk)

    if request.method == "POST":
        form = PlannerProjectEditForm(request.POST, instance=project)
        if form.is_valid():
            with transaction.atomic():
                updated_proj = form.save(commit=False)
                action_type = request.POST.get("action_type", "save")
                old_status = project.status

                if action_type == "resubmit" and project.status in (Project.Status.DRAFT, Project.Status.REJECTED):
                    updated_proj.status = Project.Status.PENDING_REVIEW
                    history_action = "RESUBMITTED"
                    history_note = "Planner modified and resubmitted proposal for administrative review."
                    msg_text = f"Project '{updated_proj.title}' resubmitted for review."
                else:
                    history_action = "UPDATED"
                    history_note = "Project parameters and progress updated by Planner."
                    msg_text = f"Project '{updated_proj.title}' updated successfully."

                updated_proj.save()

                ProjectHistory.objects.create(
                    project=updated_proj,
                    from_status=old_status,
                    to_status=updated_proj.status,
                    action=history_action,
                    changed_by=request.user,
                    comments=history_note,
                )

                log_audit_action(
                    action_type=AuditLog.ActionType.PROJECT_UPDATE,
                    module="PLANNING",
                    description=f"Planner '{request.user.username}' updated project '{updated_proj.title}' (Status: {updated_proj.status}, Progress: {updated_proj.progress_percentage}%).",
                    user=request.user,
                    record_id=updated_proj.id,
                    record_repr=str(updated_proj),
                    request=request,
                )

                if action_type == "resubmit":
                    admin_users = User.objects.filter(role=User.Role.ADMIN, is_active=True)
                    for adm in admin_users:
                        create_notification(
                            recipient=adm,
                            actor=request.user,
                            title="Project Resubmitted for Review",
                            message=f"Planner {request.user.get_full_name() or request.user.username} resubmitted '{updated_proj.title}'.",
                            notification_type=Notification.NotificationType.INFO,
                            link=f"/planning/admin/projects/{updated_proj.pk}/",
                        )

                messages.success(request, msg_text)
                return redirect("planning:planner_project_detail", pk=updated_proj.pk)
    else:
        form = PlannerProjectEditForm(instance=project)

    context = {
        "page_title": f"Edit Project: {project.title}",
        "project": project,
        "form": form,
    }
    return render(request, "planning/planner_project_form.html", context)


@planner_required
def planner_project_resubmit_view(request, pk):
    """
    POST action: Resubmits an eligible draft or rejected project directly.
    """
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])

    project = get_object_or_404(Project, pk=pk)

    is_owner = (project.created_by == request.user or project.lead_planner == request.user)
    is_admin = (request.user.role == User.Role.ADMIN)

    if not is_owner and not is_admin:
        return render_access_denied(request, message="You do not have permission to resubmit this project.")

    if project.status not in (Project.Status.DRAFT, Project.Status.REJECTED):
        messages.warning(request, f"Project '{project.title}' cannot be resubmitted from status '{project.status}'.")
        return redirect("planning:planner_project_detail", pk=project.pk)

    with transaction.atomic():
        old_status = project.status
        project.status = Project.Status.PENDING_REVIEW
        project.save(update_fields=["status", "updated_at"])

        ProjectHistory.objects.create(
            project=project,
            from_status=old_status,
            to_status=project.status,
            action="RESUBMITTED",
            changed_by=request.user,
            comments="Resubmitted for administrative review.",
        )

        log_audit_action(
            action_type=AuditLog.ActionType.PROJECT_STATUS,
            module="PLANNING",
            description=f"Planner '{request.user.username}' resubmitted project '{project.title}'.",
            user=request.user,
            record_id=project.id,
            record_repr=str(project),
            request=request,
        )

        admin_users = User.objects.filter(role=User.Role.ADMIN, is_active=True)
        for adm in admin_users:
            create_notification(
                recipient=adm,
                actor=request.user,
                title="Project Resubmitted for Review",
                message=f"Planner {request.user.get_full_name() or request.user.username} resubmitted '{project.title}'.",
                notification_type=Notification.NotificationType.INFO,
                link=f"/planning/admin/projects/{project.pk}/",
            )

    messages.success(request, f"Project '{project.title}' resubmitted for administrative review.")
    return redirect("planning:planner_project_detail", pk=project.pk)


# ------------------------------------------------------------------------------
# 3. All Projects Module
# ------------------------------------------------------------------------------

@planner_required
def planner_all_projects_view(request):
    """
    Platform-wide project catalog for Planners.
    Excludes private drafts of other planners while showing all approved,
    in-progress, completed, and public municipal initiatives.
    """
    search_query = request.GET.get("q", "").strip()
    city_filter = request.GET.get("city", "").strip()
    department_filter = request.GET.get("department", "").strip()
    category_filter = request.GET.get("category", "").strip()
    status_filter = request.GET.get("status", "").strip()
    priority_filter = request.GET.get("priority", "").strip()

    # Exclude other planners' private drafts
    qs = Project.objects.filter(
        Q(status__in=[
            Project.Status.APPROVED,
            Project.Status.IN_PROGRESS,
            Project.Status.COMPLETED,
            Project.Status.PENDING_REVIEW,
            Project.Status.REJECTED,
            Project.Status.ON_HOLD,
        ])
        | Q(created_by=request.user)
        | Q(lead_planner=request.user)
    ).select_related("city", "department", "created_by").order_by("-created_at")

    if search_query:
        qs = qs.filter(
            Q(title__icontains=search_query)
            | Q(code__icontains=search_query)
            | Q(description__icontains=search_query)
            | Q(location__icontains=search_query)
        )

    if city_filter:
        qs = qs.filter(city_id=city_filter)
    if department_filter:
        qs = qs.filter(department_id=department_filter)
    if category_filter:
        qs = qs.filter(category=category_filter)
    if status_filter:
        qs = qs.filter(status=status_filter)
    if priority_filter:
        qs = qs.filter(priority=priority_filter)

    paginator = Paginator(qs, 12)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    cities = City.objects.filter(is_active=True).order_by("name")
    departments = Department.objects.filter(is_active=True).order_by("name")

    context = {
        "page_title": "All Municipal Projects",
        "projects": page_obj,
        "page_obj": page_obj,
        "search_query": search_query,
        "city_filter": city_filter,
        "department_filter": department_filter,
        "category_filter": category_filter,
        "status_filter": status_filter,
        "priority_filter": priority_filter,
        "cities": cities,
        "departments": departments,
        "category_choices": Project.Category.choices,
        "status_choices": Project.Status.choices,
        "priority_choices": Project.Priority.choices,
        "total_count": qs.count(),
    }
    return render(request, "planning/planner_all_projects.html", context)


# ------------------------------------------------------------------------------
# 4. Infrastructure Planning Module
# ------------------------------------------------------------------------------

@planner_required
def planner_infrastructure_view(request):
    """
    Infrastructure Planning: Catalog of proposals across 8 critical infrastructure categories.
    """
    category_filter = request.GET.get("category", "").strip()
    city_filter = request.GET.get("city", "").strip()
    status_filter = request.GET.get("status", "").strip()
    search_query = request.GET.get("q", "").strip()

    qs = InfrastructureProposal.objects.select_related("city", "project", "created_by").order_by("-created_at")

    if category_filter:
        qs = qs.filter(category=category_filter)
    if city_filter:
        qs = qs.filter(city_id=city_filter)
    if status_filter:
        qs = qs.filter(status=status_filter)
    if search_query:
        qs = qs.filter(
            Q(title__icontains=search_query)
            | Q(requirements__icontains=search_query)
            | Q(expected_outcomes__icontains=search_query)
        )

    paginator = Paginator(qs, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    cities = City.objects.filter(is_active=True).order_by("name")

    context = {
        "page_title": "Infrastructure Planning",
        "proposals": page_obj,
        "page_obj": page_obj,
        "category_filter": category_filter,
        "city_filter": city_filter,
        "status_filter": status_filter,
        "search_query": search_query,
        "cities": cities,
        "category_choices": InfrastructureProposal.Category.choices,
        "status_choices": InfrastructureProposal.Status.choices,
        "total_count": qs.count(),
    }
    return render(request, "planning/planner_infrastructure.html", context)


@planner_required
def planner_infrastructure_create_view(request):
    """
    Creates a new municipal infrastructure proposal.
    """
    if request.method == "POST":
        form = InfrastructureProposalForm(request.POST)
        if form.is_valid():
            proposal = form.save(commit=False)
            proposal.created_by = request.user

            action_type = request.POST.get("action_type", "draft")
            if action_type == "submit":
                proposal.status = InfrastructureProposal.Status.SUBMITTED
                msg_text = f"Infrastructure proposal '{proposal.title}' submitted."
            else:
                proposal.status = InfrastructureProposal.Status.DRAFT
                msg_text = f"Infrastructure proposal draft '{proposal.title}' saved."

            proposal.save()

            if proposal.status == InfrastructureProposal.Status.SUBMITTED:
                _notify_admins(
                    request.user,
                    title=f"Infrastructure proposal submitted: {proposal.title}",
                    message=f"'{proposal.title}' is awaiting administrative review.",
                    link=f"/planning/infrastructure/{proposal.pk}/",
                )

            log_audit_action(
                action_type=AuditLog.ActionType.INFRA_CREATE,
                module="INFRASTRUCTURE",
                description=f"Planner '{request.user.username}' authored infrastructure proposal '{proposal.title}' ({proposal.category}, Status: {proposal.status}).",
                user=request.user,
                record_id=proposal.id,
                record_repr=str(proposal),
                request=request,
            )

            messages.success(request, msg_text)
            return redirect("planning:planner_infrastructure")
    else:
        form = InfrastructureProposalForm()

    context = {
        "page_title": "Create Infrastructure Proposal",
        "form": form,
    }
    return render(request, "planning/planner_infrastructure_form.html", context)


@planner_required
def planner_infrastructure_detail_view(request, pk):
    """
    Displays full details of an infrastructure proposal.
    """
    proposal = get_object_or_404(
        InfrastructureProposal.objects.select_related("city", "project", "created_by"),
        pk=pk,
    )
    is_admin = _is_admin(request.user)
    is_owner = proposal.created_by_id == request.user.id
    if is_admin:
        can_edit = proposal.status != InfrastructureProposal.Status.COMPLETED
    else:
        can_edit = is_owner and proposal.status in INFRA_AUTHOR_EDITABLE

    context = {
        "page_title": f"Infrastructure: {proposal.title}",
        "proposal": proposal,
        "can_edit": can_edit,
        "can_review": is_admin,
        "next_statuses": [
            (value, InfrastructureProposal.Status(value).label)
            for value in INFRA_TRANSITIONS.get(proposal.status, [])
        ] if is_admin else [],
    }
    return render(request, "planning/planner_infrastructure_detail.html", context)


# ------------------------------------------------------------------------------
# 5. Sustainability Module
# ------------------------------------------------------------------------------

@planner_required
def planner_sustainability_view(request):
    """
    Sustainability Planning: Initiatives catalog across 8 ecological focus areas.
    """
    focus_filter = request.GET.get("focus_area", "").strip()
    city_filter = request.GET.get("city", "").strip()
    status_filter = request.GET.get("status", "").strip()
    search_query = request.GET.get("q", "").strip()

    qs = SustainabilityInitiative.objects.select_related("city", "project", "created_by").order_by("-created_at")

    if focus_filter:
        qs = qs.filter(focus_area=focus_filter)
    if city_filter:
        qs = qs.filter(city_id=city_filter)
    if status_filter:
        qs = qs.filter(status=status_filter)
    if search_query:
        qs = qs.filter(
            Q(title__icontains=search_query)
            | Q(description__icontains=search_query)
            | Q(targets__icontains=search_query)
        )

    paginator = Paginator(qs, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    cities = City.objects.filter(is_active=True).order_by("name")

    context = {
        "page_title": "Sustainability & Climate Resilience",
        "initiatives": page_obj,
        "page_obj": page_obj,
        "focus_filter": focus_filter,
        "city_filter": city_filter,
        "status_filter": status_filter,
        "search_query": search_query,
        "cities": cities,
        "focus_choices": SustainabilityInitiative.FocusArea.choices,
        "status_choices": SustainabilityInitiative.Status.choices,
        "total_count": qs.count(),
    }
    return render(request, "planning/planner_sustainability.html", context)


@planner_required
def planner_sustainability_create_view(request):
    """
    Creates a municipal sustainability initiative.
    """
    if request.method == "POST":
        form = SustainabilityInitiativeForm(request.POST)
        if form.is_valid():
            initiative = form.save(commit=False)
            initiative.created_by = request.user
            initiative.save()

            log_audit_action(
                action_type=AuditLog.ActionType.SUSTAIN_CREATE,
                module="SUSTAINABILITY",
                description=f"Planner '{request.user.username}' created sustainability initiative '{initiative.title}' ({initiative.focus_area}).",
                user=request.user,
                record_id=initiative.id,
                record_repr=str(initiative),
                request=request,
            )

            messages.success(request, f"Sustainability initiative '{initiative.title}' created.")
            return redirect("planning:planner_sustainability")
    else:
        form = SustainabilityInitiativeForm()

    context = {
        "page_title": "New Sustainability Initiative",
        "form": form,
    }
    return render(request, "planning/planner_sustainability_form.html", context)


@planner_required
def planner_sustainability_detail_view(request, pk):
    """
    Displays details of a sustainability initiative.
    """
    initiative = get_object_or_404(
        SustainabilityInitiative.objects.select_related("city", "project", "created_by"),
        pk=pk,
    )
    is_admin = _is_admin(request.user)
    is_owner = initiative.created_by_id == request.user.id
    if is_admin:
        can_edit = initiative.status != SustainabilityInitiative.Status.ACHIEVED
        table = SUSTAIN_TRANSITIONS
    else:
        can_edit = is_owner and initiative.status in SUSTAIN_AUTHOR_EDITABLE
        table = SUSTAIN_AUTHOR_TRANSITIONS if is_owner else {}

    context = {
        "page_title": f"Sustainability: {initiative.title}",
        "initiative": initiative,
        "can_edit": can_edit,
        "next_statuses": [
            (value, SustainabilityInitiative.Status(value).label)
            for value in table.get(initiative.status, [])
        ],
    }
    return render(request, "planning/planner_sustainability_detail.html", context)


# ------------------------------------------------------------------------------
# 6. Planner Milestones Management
# ------------------------------------------------------------------------------

@planner_required
def planner_milestone_add_view(request, pk):
    """
    Allows a Planner to add delivery milestones to their own project.
    """
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])

    project = get_object_or_404(Project, pk=pk)

    is_owner = (project.created_by == request.user or project.lead_planner == request.user)
    is_admin = (request.user.role == User.Role.ADMIN)

    if not is_owner and not is_admin:
        return render_access_denied(request, message="You do not have permission to add milestones to this project.")

    form = ProjectMilestoneForm(request.POST)
    if form.is_valid():
        milestone = form.save(commit=False)
        milestone.project = project
        if milestone.is_completed:
            milestone.completed_at = timezone.now()
        milestone.save()

        messages.success(request, f"Milestone '{milestone.title}' added.")
    else:
        messages.error(request, "Failed to add milestone. Verify form fields.")

    return redirect("planning:planner_project_detail", pk=project.pk)


@planner_required
def planner_milestone_toggle_view(request, project_pk, milestone_pk):
    """
    Allows a Planner to toggle milestone completion on their approved/in-progress project.
    """
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])

    project = get_object_or_404(Project, pk=project_pk)
    milestone = get_object_or_404(ProjectMilestone, pk=milestone_pk, project=project)

    is_owner = (project.created_by == request.user or project.lead_planner == request.user)
    is_admin = (request.user.role == User.Role.ADMIN)

    if not is_owner and not is_admin:
        return render_access_denied(request, message="You do not have permission to update milestones for this project.")

    milestone.is_completed = not milestone.is_completed
    milestone.completed_at = timezone.now() if milestone.is_completed else None
    milestone.save(update_fields=["is_completed", "completed_at"])

    status_str = "completed" if milestone.is_completed else "marked pending"
    messages.success(request, f"Milestone '{milestone.title}' {status_str}.")
    return redirect("planning:planner_project_detail", pk=project.pk)


# ------------------------------------------------------------------------------
# Phase 7: Public Viewer Module Views (Read-Only Transparency)
# ------------------------------------------------------------------------------

@viewer_required
def viewer_project_list_view(request):
    """
    Public City Projects Portal:
    Read-only catalog for citizens and viewers.
    Strictly displays projects with status: APPROVED, IN_PROGRESS, or COMPLETED.
    Drafts, pending reviews, and rejected projects are strictly excluded.
    """
    search_query = request.GET.get("q", "").strip()
    city_filter = request.GET.get("city", "").strip()
    category_filter = request.GET.get("category", "").strip()
    status_filter = request.GET.get("status", "").strip()

    # Public visibility whitelist
    PUBLIC_STATUSES = [Project.Status.APPROVED, Project.Status.IN_PROGRESS, Project.Status.COMPLETED]
    qs = Project.objects.filter(status__in=PUBLIC_STATUSES).select_related("city", "department").order_by("-updated_at")

    if search_query:
        qs = qs.filter(
            Q(title__icontains=search_query)
            | Q(code__icontains=search_query)
            | Q(description__icontains=search_query)
            | Q(location__icontains=search_query)
        )

    if city_filter:
        qs = qs.filter(city_id=city_filter)
    if category_filter:
        qs = qs.filter(category=category_filter)
    if status_filter and status_filter in PUBLIC_STATUSES:
        qs = qs.filter(status=status_filter)

    paginator = Paginator(qs, 9)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    cities = City.objects.filter(is_active=True).order_by("name")

    context = {
        "page_title": "Public City Development Projects",
        "projects": page_obj,
        "page_obj": page_obj,
        "search_query": search_query,
        "city_filter": city_filter,
        "category_filter": category_filter,
        "status_filter": status_filter,
        "cities": cities,
        "category_choices": Project.Category.choices,
        "status_choices": [
            (Project.Status.APPROVED, "Approved"),
            (Project.Status.IN_PROGRESS, "In Progress"),
            (Project.Status.COMPLETED, "Completed"),
        ],
        "total_count": qs.count(),
    }
    return render(request, "planning/viewer_project_list.html", context)


@viewer_required
def viewer_project_detail_view(request, pk):
    """
    Public Project Detail View:
    Displays public objectives, progress percentage, approved public budget, and milestones.
    Zero internal administrative notes or confidential reviewer comments exposed.
    """
    PUBLIC_STATUSES = [Project.Status.APPROVED, Project.Status.IN_PROGRESS, Project.Status.COMPLETED]
    project = get_object_or_404(
        Project.objects.select_related("city", "department"),
        pk=pk,
        status__in=PUBLIC_STATUSES,
    )

    milestones = project.milestones.all().order_by("order", "target_date")

    context = {
        "page_title": f"Project: {project.title}",
        "project": project,
        "milestones": milestones,
    }
    return render(request, "planning/viewer_project_detail.html", context)


@viewer_required
def viewer_sustainability_view(request):
    """
    Public Sustainability Portal:
    Citizen visibility into verified ecological initiatives, renewable energy targets,
    and urban resilience milestones.
    Strictly excludes unapproved proposals.
    """
    PUBLIC_STATUSES = [SustainabilityInitiative.Status.ACTIVE, SustainabilityInitiative.Status.ACHIEVED]

    focus_filter = request.GET.get("focus_area", "").strip()
    city_filter = request.GET.get("city", "").strip()
    search_query = request.GET.get("q", "").strip()

    qs = SustainabilityInitiative.objects.filter(status__in=PUBLIC_STATUSES).select_related("city", "project").order_by("-updated_at")

    if focus_filter:
        qs = qs.filter(focus_area=focus_filter)
    if city_filter:
        qs = qs.filter(city_id=city_filter)
    if search_query:
        qs = qs.filter(
            Q(title__icontains=search_query)
            | Q(description__icontains=search_query)
            | Q(targets__icontains=search_query)
        )

    paginator = Paginator(qs, 9)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    cities = City.objects.filter(is_active=True).order_by("name")

    context = {
        "page_title": "Public Sustainability & Climate Resilience",
        "initiatives": page_obj,
        "page_obj": page_obj,
        "focus_filter": focus_filter,
        "city_filter": city_filter,
        "search_query": search_query,
        "cities": cities,
        "focus_choices": SustainabilityInitiative.FocusArea.choices,
        "total_count": qs.count(),
    }
    return render(request, "planning/viewer_sustainability.html", context)




# ------------------------------------------------------------------------------
# 7. Infrastructure & Sustainability: Editing and Review Workflow
# ------------------------------------------------------------------------------

# Statuses in which the author may still change an infrastructure proposal.
INFRA_AUTHOR_EDITABLE = {
    InfrastructureProposal.Status.DRAFT,
    InfrastructureProposal.Status.REJECTED,
}

# Allowed administrative transitions for infrastructure proposals.
INFRA_TRANSITIONS = {
    InfrastructureProposal.Status.SUBMITTED: [
        InfrastructureProposal.Status.APPROVED,
        InfrastructureProposal.Status.REJECTED,
    ],
    InfrastructureProposal.Status.APPROVED: [InfrastructureProposal.Status.IN_PROGRESS],
    InfrastructureProposal.Status.IN_PROGRESS: [InfrastructureProposal.Status.COMPLETED],
}

# Statuses in which the author may still change a sustainability initiative.
SUSTAIN_AUTHOR_EDITABLE = {
    SustainabilityInitiative.Status.PROPOSED,
    SustainabilityInitiative.Status.DEFERRED,
}

# Allowed transitions for sustainability initiatives.
SUSTAIN_TRANSITIONS = {
    SustainabilityInitiative.Status.PROPOSED: [
        SustainabilityInitiative.Status.UNDER_REVIEW,
        SustainabilityInitiative.Status.DEFERRED,
    ],
    SustainabilityInitiative.Status.UNDER_REVIEW: [
        SustainabilityInitiative.Status.ACTIVE,
        SustainabilityInitiative.Status.DEFERRED,
        SustainabilityInitiative.Status.PROPOSED,
    ],
    SustainabilityInitiative.Status.ACTIVE: [
        SustainabilityInitiative.Status.ACHIEVED,
        SustainabilityInitiative.Status.DEFERRED,
    ],
    SustainabilityInitiative.Status.DEFERRED: [SustainabilityInitiative.Status.PROPOSED],
}

# Transitions an author (non-admin) may trigger on their own initiative.
SUSTAIN_AUTHOR_TRANSITIONS = {
    SustainabilityInitiative.Status.PROPOSED: [SustainabilityInitiative.Status.UNDER_REVIEW],
    SustainabilityInitiative.Status.DEFERRED: [SustainabilityInitiative.Status.PROPOSED],
}


def _is_admin(user):
    return user.is_superuser or getattr(user, "role", None) == User.Role.ADMIN


def _notify_admins(actor, title, message, link=""):
    """Dispatch an in-app notification to every active administrator except the actor."""
    admins = User.objects.filter(role=User.Role.ADMIN, is_active=True).exclude(pk=actor.pk)
    for admin_user in admins:
        create_notification(
            recipient=admin_user,
            actor=actor,
            title=title,
            message=message,
            notification_type=Notification.NotificationType.INFO,
            link=link,
        )


@planner_required
def planner_infrastructure_edit_view(request, pk):
    """
    Edit an infrastructure proposal. Authors may edit while it is a Draft or
    Rejected; administrators may edit any proposal that is not yet Completed.
    Submitting an edited proposal sends it (back) into the review queue.
    """
    proposal = get_object_or_404(InfrastructureProposal, pk=pk)
    is_admin = _is_admin(request.user)
    is_owner = proposal.created_by_id == request.user.id

    if not (is_owner or is_admin):
        return render_access_denied(
            request, message="Only the proposal author or an administrator can edit this proposal."
        )

    locked = (
        proposal.status == InfrastructureProposal.Status.COMPLETED
        if is_admin
        else proposal.status not in INFRA_AUTHOR_EDITABLE
    )
    if locked:
        messages.warning(
            request,
            f"This proposal is '{proposal.get_status_display()}' and can no longer be edited.",
        )
        return redirect("planning:planner_infrastructure_detail", pk=proposal.pk)

    if request.method == "POST":
        form = InfrastructureProposalForm(request.POST, instance=proposal)
        if form.is_valid():
            old_status = proposal.status
            proposal = form.save(commit=False)

            if request.POST.get("action_type") == "submit":
                proposal.status = InfrastructureProposal.Status.SUBMITTED
                msg_text = f"Infrastructure proposal '{proposal.title}' updated and submitted for review."
            else:
                # Saving as a draft re-opens a rejected proposal for further work.
                if old_status in INFRA_AUTHOR_EDITABLE:
                    proposal.status = InfrastructureProposal.Status.DRAFT
                msg_text = f"Infrastructure proposal '{proposal.title}' updated."
            proposal.save()

            log_audit_action(
                action_type=AuditLog.ActionType.INFRA_UPDATE,
                module="INFRASTRUCTURE",
                description=(
                    f"User '{request.user.username}' edited infrastructure proposal "
                    f"'{proposal.title}' (Status: {old_status} -> {proposal.status})."
                ),
                user=request.user,
                record_id=proposal.id,
                record_repr=str(proposal),
                request=request,
            )

            if proposal.status == InfrastructureProposal.Status.SUBMITTED and old_status != proposal.status:
                _notify_admins(
                    request.user,
                    title=f"Infrastructure proposal submitted: {proposal.title}",
                    message=f"'{proposal.title}' is awaiting administrative review.",
                    link=f"/planning/infrastructure/{proposal.pk}/",
                )

            messages.success(request, msg_text)
            return redirect("planning:planner_infrastructure_detail", pk=proposal.pk)
    else:
        form = InfrastructureProposalForm(instance=proposal)

    context = {
        "page_title": f"Edit Infrastructure Proposal: {proposal.title}",
        "form": form,
        "proposal": proposal,
        "is_edit": True,
    }
    return render(request, "planning/planner_infrastructure_form.html", context)


@admin_required
def admin_infrastructure_status_view(request, pk):
    """
    Administrative review of an infrastructure proposal:
    Submitted -> Approved/Rejected, Approved -> In Progress -> Completed.
    """
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])

    proposal = get_object_or_404(InfrastructureProposal, pk=pk)
    new_status = request.POST.get("status", "").strip()
    comments = request.POST.get("comments", "").strip()
    old_status = proposal.status

    allowed = INFRA_TRANSITIONS.get(old_status, [])
    if new_status not in allowed:
        messages.error(
            request,
            f"Cannot move a '{proposal.get_status_display()}' proposal to '{new_status or 'unknown'}'.",
        )
        return redirect("planning:planner_infrastructure_detail", pk=proposal.pk)

    if new_status == InfrastructureProposal.Status.REJECTED and not comments:
        messages.error(request, "A reason is required when rejecting an infrastructure proposal.")
        return redirect("planning:planner_infrastructure_detail", pk=proposal.pk)

    proposal.status = new_status
    proposal.save(update_fields=["status", "updated_at"])

    new_label = proposal.get_status_display()
    log_audit_action(
        action_type=AuditLog.ActionType.INFRA_UPDATE,
        module="INFRASTRUCTURE",
        description=(
            f"Admin '{request.user.username}' moved infrastructure proposal '{proposal.title}' "
            f"from {old_status} to {new_status}. {comments}"
        ),
        user=request.user,
        record_id=proposal.id,
        record_repr=str(proposal),
        request=request,
    )

    if proposal.created_by_id and proposal.created_by_id != request.user.id:
        notif_type = (
            Notification.NotificationType.DANGER
            if new_status == InfrastructureProposal.Status.REJECTED
            else Notification.NotificationType.SUCCESS
        )
        create_notification(
            recipient=proposal.created_by,
            actor=request.user,
            title=f"Infrastructure proposal {new_label}: {proposal.title}",
            message=f"Your proposal '{proposal.title}' is now '{new_label}'." + (f" Note: {comments}" if comments else ""),
            notification_type=notif_type,
            link=f"/planning/infrastructure/{proposal.pk}/",
        )

    messages.success(request, f"Infrastructure proposal moved to '{new_label}'.")
    return redirect("planning:planner_infrastructure_detail", pk=proposal.pk)


@planner_required
def planner_sustainability_edit_view(request, pk):
    """
    Edit a sustainability initiative. Authors may edit while it is Proposed or
    Deferred; administrators may edit any initiative that has not been Achieved.
    """
    initiative = get_object_or_404(SustainabilityInitiative, pk=pk)
    is_admin = _is_admin(request.user)
    is_owner = initiative.created_by_id == request.user.id

    if not (is_owner or is_admin):
        return render_access_denied(
            request, message="Only the initiative author or an administrator can edit this initiative."
        )

    locked = (
        initiative.status == SustainabilityInitiative.Status.ACHIEVED
        if is_admin
        else initiative.status not in SUSTAIN_AUTHOR_EDITABLE
    )
    if locked:
        messages.warning(
            request,
            f"This initiative is '{initiative.get_status_display()}' and can no longer be edited.",
        )
        return redirect("planning:planner_sustainability_detail", pk=initiative.pk)

    if request.method == "POST":
        form = SustainabilityInitiativeForm(request.POST, instance=initiative)
        if form.is_valid():
            initiative = form.save()

            log_audit_action(
                action_type=AuditLog.ActionType.SUSTAIN_UPDATE,
                module="SUSTAINABILITY",
                description=f"User '{request.user.username}' edited sustainability initiative '{initiative.title}'.",
                user=request.user,
                record_id=initiative.id,
                record_repr=str(initiative),
                request=request,
            )
            messages.success(request, f"Sustainability initiative '{initiative.title}' updated.")
            return redirect("planning:planner_sustainability_detail", pk=initiative.pk)
    else:
        form = SustainabilityInitiativeForm(instance=initiative)

    context = {
        "page_title": f"Edit Sustainability Initiative: {initiative.title}",
        "form": form,
        "initiative": initiative,
        "is_edit": True,
    }
    return render(request, "planning/planner_sustainability_form.html", context)


@planner_required
def sustainability_status_update_view(request, pk):
    """
    Moves a sustainability initiative through its lifecycle.
    Authors may submit for review (Proposed -> Under Review) or reopen a Deferred
    initiative; administrators may activate, defer, or mark targets as achieved.
    Only Active/Achieved initiatives are visible on the public viewer portal.
    """
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])

    initiative = get_object_or_404(SustainabilityInitiative, pk=pk)
    is_admin = _is_admin(request.user)
    is_owner = initiative.created_by_id == request.user.id

    if not (is_owner or is_admin):
        return render_access_denied(
            request, message="Only the initiative author or an administrator can change its status."
        )

    new_status = request.POST.get("status", "").strip()
    old_status = initiative.status
    table = SUSTAIN_TRANSITIONS if is_admin else SUSTAIN_AUTHOR_TRANSITIONS

    if new_status not in table.get(old_status, []):
        messages.error(
            request,
            f"Cannot move a '{initiative.get_status_display()}' initiative to '{new_status or 'unknown'}'.",
        )
        return redirect("planning:planner_sustainability_detail", pk=initiative.pk)

    initiative.status = new_status
    initiative.save(update_fields=["status", "updated_at"])
    new_label = initiative.get_status_display()

    log_audit_action(
        action_type=AuditLog.ActionType.SUSTAIN_UPDATE,
        module="SUSTAINABILITY",
        description=(
            f"User '{request.user.username}' moved sustainability initiative "
            f"'{initiative.title}' from {old_status} to {new_status}."
        ),
        user=request.user,
        record_id=initiative.id,
        record_repr=str(initiative),
        request=request,
    )

    if new_status == SustainabilityInitiative.Status.UNDER_REVIEW:
        _notify_admins(
            request.user,
            title=f"Sustainability initiative awaiting review: {initiative.title}",
            message=f"'{initiative.title}' was submitted for review.",
            link=f"/planning/sustainability/{initiative.pk}/",
        )
    elif initiative.created_by_id and initiative.created_by_id != request.user.id:
        create_notification(
            recipient=initiative.created_by,
            actor=request.user,
            title=f"Sustainability initiative {new_label}: {initiative.title}",
            message=f"Your initiative '{initiative.title}' is now '{new_label}'.",
            notification_type=Notification.NotificationType.INFO,
            link=f"/planning/sustainability/{initiative.pk}/",
        )

    messages.success(request, f"Sustainability initiative moved to '{new_label}'.")
    return redirect("planning:planner_sustainability_detail", pk=initiative.pk)


# ------------------------------------------------------------------------------
# 8. Milestone editing and removal (project owners and administrators)
# ------------------------------------------------------------------------------

def _milestone_access(request, project_pk, milestone_pk):
    project = get_object_or_404(Project, pk=project_pk)
    milestone = get_object_or_404(ProjectMilestone, pk=milestone_pk, project=project)
    is_admin = _is_admin(request.user)
    is_owner = project.created_by_id == request.user.id or project.lead_planner_id == request.user.id
    return project, milestone, (is_admin or is_owner), is_admin


def _project_detail_redirect(user, project):
    if _is_admin(user):
        return redirect("planning:admin_project_detail", pk=project.pk)
    return redirect("planning:planner_project_detail", pk=project.pk)


@planner_required
def milestone_edit_view(request, project_pk, milestone_pk):
    project, milestone, allowed, _ = _milestone_access(request, project_pk, milestone_pk)
    if not allowed:
        return render_access_denied(request, message="You do not have permission to edit milestones for this project.")

    if request.method == "POST":
        was_completed = milestone.is_completed
        form = ProjectMilestoneForm(request.POST, instance=milestone)
        if form.is_valid():
            milestone = form.save(commit=False)
            if milestone.is_completed and not was_completed:
                milestone.completed_at = timezone.now()
            elif not milestone.is_completed:
                milestone.completed_at = None
            milestone.save()
            messages.success(request, f"Milestone '{milestone.title}' updated.")
            return _project_detail_redirect(request.user, project)
    else:
        form = ProjectMilestoneForm(instance=milestone)

    return render(request, "planning/milestone_edit.html", {
        "page_title": "Edit Milestone",
        "form": form,
        "project": project,
        "milestone": milestone,
        "is_admin_view": _is_admin(request.user),
    })


@planner_required
def milestone_delete_view(request, project_pk, milestone_pk):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    project, milestone, allowed, _ = _milestone_access(request, project_pk, milestone_pk)
    if not allowed:
        return render_access_denied(request, message="You do not have permission to delete milestones for this project.")

    title = milestone.title
    milestone.delete()
    messages.success(request, f"Milestone '{title}' deleted.")
    return _project_detail_redirect(request.user, project)

