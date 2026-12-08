"""
UrbanVerse - Authentication and User Management Views
Phase 2: Complete role-based authentication, user management, and session control.
"""

import json
from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q, Count, Sum, Avg
from django.http import HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from core.models import City, Department, AuditLog
from core.services import log_audit_action
from planning.models import Project
from .forms import (
    AdminUserCreationForm,
    AdminUserEditForm,
    CustomPasswordChangeForm,
    LoginForm,
    ProfileEditForm,
)
from .models import User
from .permissions import (
    admin_required,
    analyst_required,
    planner_required,
    viewer_required,
)
from .services import get_dashboard_redirect_url


# ==============================================================================
# AUTHENTICATION & LOGIN / LOGOUT
# ==============================================================================
@never_cache
def login_view(request):
    """
    Handles user login supporting Username or Email identification.
    Renders the modern 3D logo landing page.
    """
    if request.user.is_authenticated:
        return redirect(get_dashboard_redirect_url(request.user, request))

    next_url = request.GET.get("next") or request.POST.get("next") or ""
    is_logged_out_query = request.GET.get("logged_out") == "1"
    has_one_time_flag = request.session.pop("logged_out", False)
    play_full_intro = is_logged_out_query and has_one_time_flag

    if request.method == "POST":
        form = LoginForm(request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            log_audit_action(
                action_type="LOGIN",
                module="SECURITY",
                description=f"User '{user.username}' successfully authenticated into {user.get_role_display()} workspace.",
                user=user,
                request=request,
            )

            if form.cleaned_data.get("remember_me"):
                request.session.set_expiry(1209600)  # 14 days
            else:
                request.session.set_expiry(0)

            messages.success(request, f"Welcome to UrbanVerse, {user.get_full_name() or user.username}!")
            return redirect(get_dashboard_redirect_url(user, request, next_url=next_url))
        else:
            messages.error(request, "Unable to sign in. Please verify your credentials.")
    else:
        form = LoginForm()

    context = {
        "form": form,
        "next": next_url,
        "play_full_intro": play_full_intro,
    }
    return render(request, "core/login.html", context)


@never_cache
def logout_view(request):
    """
    Terminates the authenticated session and redirects to /login/?logged_out=1.
    Sets a one-time session flag so that the 3D logo landing animation plays
    only once and not on page refresh.
    """
    if request.user.is_authenticated:
        log_audit_action(
            action_type="LOGOUT",
            module="SECURITY",
            description=f"User '{request.user.username}' signed out securely.",
            user=request.user,
            request=request,
        )
    logout(request)
    request.session["logged_out"] = True
    messages.info(request, "You have been logged out securely from UrbanVerse.")

    response = redirect("/login/?logged_out=1")
    response["Cache-Control"] = "no-cache, no-store, must-revalidate, max-age=0"
    response["Pragma"] = "no-cache"
    response["Expires"] = "0"
    return response


@login_required
def role_redirect_view(request):
    """
    Central gateway redirecting an authenticated user to their role-specific dashboard.
    """
    return redirect(get_dashboard_redirect_url(request.user, request))


def access_denied_view(request):
    """
    Direct route rendering the custom Access Denied (HTTP 403) page.
    """
    context = {
        "user_role": getattr(request.user, "role", None),
        "user_role_display": getattr(request.user, "get_role_display", lambda: "Unknown")(),
    }
    return render(request, "accounts/access_denied.html", context, status=403)


# ==============================================================================
# ROLE-BASED DASHBOARDS
# ==============================================================================
@admin_required
def admin_dashboard_view(request):
    """
    Complete Admin Dashboard: Real-time municipal metrics, project lifecycles,
    recent audit trail, user registrations, and Chart.js telemetry distributions.
    """
    total_users = User.objects.count()
    total_cities = City.objects.count()
    total_departments = Department.objects.count()
    total_projects = Project.objects.count()

    pending_approvals = Project.objects.filter(status=Project.Status.PENDING_REVIEW).count()
    approved_projects = Project.objects.filter(status=Project.Status.APPROVED).count()
    in_progress_projects = Project.objects.filter(status=Project.Status.IN_PROGRESS).count()
    completed_projects = Project.objects.filter(status=Project.Status.COMPLETED).count()

    # Project Status Distribution for Chart.js
    status_counts_dict = {choice[0]: 0 for choice in Project.Status.choices}
    for item in Project.objects.values("status").annotate(count=Count("id")):
        status_counts_dict[item["status"]] = item["count"]

    status_labels = [str(choice[1]) for choice in Project.Status.choices]
    status_values = [status_counts_dict[choice[0]] for choice in Project.Status.choices]

    # Project Category Distribution for Chart.js
    category_counts_dict = {choice[0]: 0 for choice in Project.Category.choices}
    for item in Project.objects.values("category").annotate(count=Count("id")):
        category_counts_dict[item["category"]] = item["count"]

    category_labels = [str(choice[1]) for choice in Project.Category.choices]
    category_values = [category_counts_dict[choice[0]] for choice in Project.Category.choices]

    # City-wise Project Allocation for Chart.js
    city_project_data = list(City.objects.annotate(project_count=Count("projects")).values("name", "project_count").order_by("-project_count")[:7])
    city_labels = [c["name"] for c in city_project_data]
    city_values = [c["project_count"] for c in city_project_data]

    # Active Projects Metric
    active_projects = Project.objects.filter(status__in=[Project.Status.APPROVED, Project.Status.IN_PROGRESS]).count()

    # AI Proposal Generation Statistics
    from ai_engine.models import AIInteraction
    total_ai_requests = AIInteraction.objects.count()
    ai_proposals_count = Project.objects.filter(problem_statement__gt="").count()
    ai_success_count = AIInteraction.objects.filter(status__in=[AIInteraction.Status.SUCCESS, AIInteraction.Status.SIMULATED]).count()
    ai_reliability = round((ai_success_count / total_ai_requests * 100), 1) if total_ai_requests > 0 else 100.0
    total_ai_tokens = AIInteraction.objects.aggregate(total=Sum("total_tokens"))["total"] or 0

    # Recent Records
    recent_projects = Project.objects.select_related("city", "created_by").order_by("-created_at")[:5]
    recent_users = User.objects.order_by("-date_joined")[:5]
    pending_queue = Project.objects.filter(status=Project.Status.PENDING_REVIEW).select_related("city", "created_by").order_by("-created_at")[:5]
    recent_audits = AuditLog.objects.select_related("user").order_by("-timestamp")[:6]

    context = {
        "role_name": "Admin",
        "role_code": "ADMIN",
        "dashboard_title": "Smart City Administration Console",
        "description": "System configuration, municipal jurisdictions, project lifecycles, and security audit monitoring.",
        "active_nav": "dashboard",
        # Live Database Metrics
        "total_users": total_users,
        "total_cities": total_cities,
        "total_departments": total_departments,
        "total_projects": total_projects,
        "active_projects": active_projects,
        "pending_approvals": pending_approvals,
        "approved_projects": approved_projects,
        "in_progress_projects": in_progress_projects,
        "completed_projects": completed_projects,
        # AI Telemetry
        "total_ai_requests": total_ai_requests,
        "ai_proposals_count": ai_proposals_count,
        "ai_reliability": ai_reliability,
        "total_ai_tokens": total_ai_tokens,
        # Chart.js JSON Payloads
        "status_labels_json": json.dumps(status_labels),
        "status_values_json": json.dumps(status_values),
        "category_labels_json": json.dumps(category_labels),
        "category_values_json": json.dumps(category_values),
        "city_labels_json": json.dumps(city_labels),
        "city_values_json": json.dumps(city_values),
        # Recent Activity Streams
        "recent_projects": recent_projects,
        "recent_users": recent_users,
        "pending_queue": pending_queue,
        "recent_audits": recent_audits,
    }
    return render(request, "admin/dashboard.html", context)


@planner_required
def planner_dashboard_view(request):
    """
    Government Planner Dashboard:
    Real-time database metrics scoped strictly to the authenticated Planner.
    Never exposes another Planner's private drafts.
    """
    from planning.models import ProjectMilestone
    from core.models import Notification

    my_projects = Project.objects.filter(
        Q(created_by=request.user) | Q(lead_planner=request.user)
    ).select_related("city", "department")

    my_total_projects = my_projects.count()
    my_draft_projects = my_projects.filter(status=Project.Status.DRAFT).count()
    my_pending_review = my_projects.filter(status=Project.Status.PENDING_REVIEW).count()
    my_approved = my_projects.filter(status=Project.Status.APPROVED).count()
    my_in_progress = my_projects.filter(status=Project.Status.IN_PROGRESS).count()
    my_completed = my_projects.filter(status=Project.Status.COMPLETED).count()
    my_rejected = my_projects.filter(status=Project.Status.REJECTED).count()
    my_on_hold = my_projects.filter(status=Project.Status.ON_HOLD).count()

    # Status distribution for Chart.js
    status_counts = {choice[0]: 0 for choice in Project.Status.choices}
    for item in my_projects.values("status").annotate(count=Count("id")):
        status_counts[item["status"]] = item["count"]

    status_labels = [str(choice[1]) for choice in Project.Status.choices]
    status_values = [status_counts[choice[0]] for choice in Project.Status.choices]

    # Projects by City (for current planner)
    projects_by_city = (
        my_projects.values("city__name")
        .annotate(count=Count("id"))
        .order_by("-count")[:5]
    )

    # Recent project activity
    recent_projects = my_projects.order_by("-updated_at")[:5]

    # Upcoming milestones for planner's projects
    upcoming_milestones = (
        ProjectMilestone.objects.filter(
            project__in=my_projects,
            is_completed=False,
        )
        .select_related("project")
        .order_by("target_date")[:5]
    )

    # Recent Admin feedback (proposals rejected or returned for changes)
    feedback_projects = (
        my_projects.exclude(admin_feedback="")
        .order_by("-updated_at")[:5]
    )

    # Recent notifications for this planner
    recent_notifications = Notification.objects.filter(
        recipient=request.user
    ).order_by("-created_at")[:5]

    context = {
        "role_name": "Government Planner",
        "role_code": "PLANNER",
        "dashboard_title": "Urban Planning & Zoning Dashboard",
        "description": "Municipal infrastructure projects, zoning development plans, and proposal management.",
        "active_nav": "dashboard",
        # Metric counts
        "my_total_projects": my_total_projects,
        "my_draft_projects": my_draft_projects,
        "my_pending_review": my_pending_review,
        "my_approved": my_approved,
        "my_in_progress": my_in_progress,
        "my_completed": my_completed,
        "my_rejected": my_rejected,
        "my_on_hold": my_on_hold,
        "draft_projects": my_draft_projects,
        "pending_review_projects": my_pending_review,
        "approved_projects": my_approved,
        "in_progress_projects": my_in_progress,
        "completed_projects": my_completed,
        "rejected_projects": my_rejected,
        "on_hold_projects": my_on_hold,
        # Chart JSON
        "status_labels_json": json.dumps(status_labels),
        "status_values_json": json.dumps(status_values),
        "status_distribution_json": json.dumps({"labels": status_labels, "data": status_values}),
        # Breakdown & activity
        "projects_by_city": projects_by_city,
        "recent_projects": recent_projects,
        "upcoming_milestones": upcoming_milestones,
        "feedback_projects": feedback_projects,
        "recent_notifications": recent_notifications,
    }
    return render(request, "planner/dashboard.html", context)


@analyst_required
def analyst_dashboard_view(request):
    """
    Phase 6: Urban Analyst Dashboard.
    Database-backed KPIs for dataset ingestion, data quality validation,
    analytics models, and AI insights.
    """
    from datahub.models import Dataset, DataValidationReport
    from analytics.models import AnalyticsModelRun, DataInsight

    all_datasets = Dataset.objects.all()
    total_datasets = all_datasets.count()
    uploaded_datasets = all_datasets.filter(status=Dataset.Status.UPLOADED).count()
    processed_datasets = all_datasets.filter(status=Dataset.Status.PROCESSED).count()
    validated_datasets = all_datasets.filter(status=Dataset.Status.VALIDATED).count()
    cleaned_datasets = all_datasets.filter(status=Dataset.Status.CLEANED).count()
    failed_datasets = all_datasets.filter(status=Dataset.Status.FAILED).count()

    total_records_analyzed = all_datasets.aggregate(total=Sum("row_count"))["total"] or 0
    available_analytics_reports = AnalyticsModelRun.objects.count()
    recent_ai_insights_count = DataInsight.objects.count()

    val_stats = DataValidationReport.objects.aggregate(avg_quality=Avg("quality_score"))
    avg_quality_score = round(float(val_stats["avg_quality"] or 100.0), 1)

    # Status Distribution for Chart.js
    status_counts = {choice[0]: 0 for choice in Dataset.Status.choices}
    for item in all_datasets.values("status").annotate(count=Count("id")):
        status_counts[item["status"]] = item["count"]

    status_labels = [str(choice[1]) for choice in Dataset.Status.choices]
    status_values = [status_counts[choice[0]] for choice in Dataset.Status.choices]

    # Category Distribution for Chart.js
    cat_counts = {choice[0]: 0 for choice in Dataset.Category.choices}
    for item in all_datasets.values("category").annotate(count=Count("id")):
        cat_counts[item["category"]] = item["count"]

    cat_labels = [str(choice[1]) for choice in Dataset.Category.choices]
    cat_values = [cat_counts[choice[0]] for choice in Dataset.Category.choices]

    recent_uploads = all_datasets.select_related("city", "uploaded_by").order_by("-created_at")[:5]
    recent_validations = DataValidationReport.objects.select_related("dataset", "validated_by").order_by("-created_at")[:5]
    recent_analytics = AnalyticsModelRun.objects.select_related("dataset", "city", "executed_by").order_by("-created_at")[:5]
    recent_insights = DataInsight.objects.select_related("dataset", "created_by").order_by("-created_at")[:5]
    failed_datasets_list = all_datasets.filter(status=Dataset.Status.FAILED).order_by("-updated_at")[:5]

    context = {
        "role_name": "Urban Analyst",
        "role_code": "ANALYST",
        "dashboard_title": "Urban Analytics & Data Hub",
        "description": "Smart city dataset exploration, simulation modeling, and KPI analytics.",
        "active_nav": "dashboard",
        # KPI Cards
        "total_datasets": total_datasets,
        "uploaded_datasets": uploaded_datasets,
        "processed_datasets": processed_datasets,
        "validated_datasets": validated_datasets,
        "cleaned_datasets": cleaned_datasets,
        "failed_datasets": failed_datasets,
        "total_records_analyzed": total_records_analyzed,
        "available_analytics_reports": available_analytics_reports,
        "recent_ai_insights_count": recent_ai_insights_count,
        "avg_quality_score": avg_quality_score,
        # Chart JSON
        "status_labels_json": json.dumps(status_labels),
        "status_values_json": json.dumps(status_values),
        "status_distribution_json": json.dumps({"labels": status_labels, "data": status_values}),
        "cat_labels_json": json.dumps(cat_labels),
        "cat_values_json": json.dumps(cat_values),
        # Activity Feeds
        "recent_uploads": recent_uploads,
        "recent_validations": recent_validations,
        "recent_analytics": recent_analytics,
        "recent_insights": recent_insights,
        "failed_datasets_list": failed_datasets_list,
    }
    return render(request, "analyst/dashboard.html", context)


@viewer_required
def viewer_dashboard_view(request):
    """
    Phase 7: Public Viewer Dashboard.
    Citizen transparency portal displaying approved civic initiatives,
    published urban analytics, and sustainability milestones.
    Strictly excludes drafts, pending review, rejected, or private planner/admin records.
    """
    from core.models import City
    from planning.models import Project, InfrastructureProposal, SustainabilityInitiative
    from analytics.models import AnalyticsModelRun, DataInsight
    from reports.models import PublishedReport

    published_cities_count = City.objects.filter(is_active=True).count()

    # Public project visibility rules: strictly APPROVED, IN_PROGRESS, COMPLETED
    public_projects_qs = Project.objects.filter(
        status__in=[Project.Status.APPROVED, Project.Status.IN_PROGRESS, Project.Status.COMPLETED]
    ).select_related("city", "department")

    approved_projects_count = public_projects_qs.filter(status=Project.Status.APPROVED).count()
    in_progress_projects_count = public_projects_qs.filter(status=Project.Status.IN_PROGRESS).count()
    completed_projects_count = public_projects_qs.filter(status=Project.Status.COMPLETED).count()
    total_public_projects = public_projects_qs.count()

    # Public infrastructure and sustainability
    published_infrastructure_count = InfrastructureProposal.objects.filter(
        status__in=[InfrastructureProposal.Status.APPROVED, InfrastructureProposal.Status.IN_PROGRESS, InfrastructureProposal.Status.COMPLETED]
    ).count()

    published_sustainability_count = SustainabilityInitiative.objects.filter(
        status__in=[SustainabilityInitiative.Status.ACTIVE, SustainabilityInitiative.Status.ACHIEVED]
    ).count()

    published_analytics_count = AnalyticsModelRun.objects.filter(is_published=True).count()
    published_insights_count = DataInsight.objects.filter(is_published=True).count()
    published_reports_count = PublishedReport.objects.filter(is_public=True).count()

    recent_public_projects = public_projects_qs.order_by("-updated_at")[:6]
    recent_sustainability = SustainabilityInitiative.objects.filter(
        status__in=[SustainabilityInitiative.Status.ACTIVE, SustainabilityInitiative.Status.ACHIEVED]
    ).select_related("city").order_by("-updated_at")[:4]
    recent_reports = PublishedReport.objects.filter(is_public=True).select_related("city").order_by("-created_at")[:4]
    recent_insights = DataInsight.objects.filter(is_published=True).select_related("dataset").order_by("-created_at")[:4]

    context = {
        "role_name": "Public Viewer",
        "role_code": "VIEWER",
        "dashboard_title": "Smart City Transparency Portal",
        "description": "Explore authorized municipal urban plans, zoning updates, and public initiatives.",
        "active_nav": "dashboard",
        # Transparency KPIs
        "published_cities_count": published_cities_count,
        "total_public_projects": total_public_projects,
        "approved_projects_count": approved_projects_count,
        "in_progress_projects_count": in_progress_projects_count,
        "completed_projects_count": completed_projects_count,
        "published_infrastructure_count": published_infrastructure_count,
        "published_sustainability_count": published_sustainability_count,
        "published_analytics_count": published_analytics_count,
        "published_insights_count": published_insights_count,
        "published_reports_count": published_reports_count,
        # Content feeds
        "recent_public_projects": recent_public_projects,
        "recent_sustainability": recent_sustainability,
        "recent_reports": recent_reports,
        "recent_insights": recent_insights,
    }
    return render(request, "viewer/dashboard.html", context)


# ==============================================================================
# USER MANAGEMENT (ADMINISTRATORS ONLY)
# ==============================================================================
@admin_required
def user_list_view(request):
    """
    Comprehensive user management table with search, role filter, status filter, and pagination.
    """
    search_query = request.GET.get("q", "").strip()
    selected_role = request.GET.get("role", "").strip()
    selected_status = request.GET.get("status", "").strip()

    users = User.objects.all().order_by("-date_joined")

    if search_query:
        users = users.filter(
            Q(username__icontains=search_query)
            | Q(email__icontains=search_query)
            | Q(first_name__icontains=search_query)
            | Q(last_name__icontains=search_query)
        )

    if selected_role in dict(User.Role.choices):
        users = users.filter(role=selected_role)

    if selected_status == "active":
        users = users.filter(is_active=True)
    elif selected_status == "inactive":
        users = users.filter(is_active=False)

    total_count = users.count()
    paginator = Paginator(users, 15)
    page_number = request.GET.get("page", 1)
    page_obj = paginator.get_page(page_number)

    context = {
        "page_title": "User Management",
        "description": "Provision, inspect, and manage system accounts across all municipal roles.",
        "users_page": page_obj,
        "total_count": total_count,
        "roles": User.Role.choices,
        "search_query": search_query,
        "selected_role": selected_role,
        "selected_status": selected_status,
    }
    return render(request, "accounts/user_list.html", context)


@admin_required
def user_create_view(request):
    """
    Administrator interface for provisioning new UrbanVerse user accounts.
    """
    if request.method == "POST":
        form = AdminUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            log_audit_action(
                action_type=AuditLog.ActionType.USER_CREATE,
                module="ACCOUNTS",
                description=f"Created user '{user.username}' with role {user.role}.",
                user=request.user,
                record_id=user.id,
                record_repr=user.username,
                request=request,
            )
            messages.success(request, f"User '{user.username}' ({user.get_role_display()}) created successfully.")
            return redirect("accounts:user_list")
    else:
        form = AdminUserCreationForm()

    context = {
        "page_title": "Create User",
        "description": "Provision a new verified platform user with role assignments.",
        "form": form,
        "form_title": "Create UrbanVerse User",
        "submit_label": "Create User",
    }
    return render(request, "accounts/user_form.html", context)


@admin_required
def user_edit_view(request, user_id):
    """
    Administrator interface for modifying user attributes and role assignment.
    """
    user_instance = get_object_or_404(User, pk=user_id)

    if request.method == "POST":
        form = AdminUserEditForm(request.POST, instance=user_instance)
        if form.is_valid():
            updated_user = form.save()
            log_audit_action(
                action_type=AuditLog.ActionType.USER_UPDATE,
                module="ACCOUNTS",
                description=f"Updated user account '{updated_user.username}' (Role: {updated_user.role}).",
                user=request.user,
                record_id=updated_user.id,
                record_repr=updated_user.username,
                request=request,
            )
            messages.success(request, f"User account '{updated_user.username}' updated successfully.")
            return redirect("accounts:user_list")
    else:
        form = AdminUserEditForm(instance=user_instance)

    context = {
        "page_title": f"Edit User: {user_instance.username}",
        "description": f"Update platform credentials, status, and role for {user_instance.username}.",
        "form": form,
        "user_instance": user_instance,
        "form_title": f"Edit User: {user_instance.username}",
        "submit_label": "Save Changes",
    }
    return render(request, "accounts/user_form.html", context)


@require_POST
@admin_required
def user_toggle_status_view(request, user_id):
    """
    Toggles the active status of a user account.
    Prevents administrators from accidentally deactivating their own session.
    """
    target_user = get_object_or_404(User, pk=user_id)

    if target_user == request.user:
        messages.error(request, "Security restriction: You cannot deactivate your own administrative account.")
        return redirect("accounts:user_list")

    target_user.is_active = not target_user.is_active
    target_user.save(update_fields=["is_active"])

    status_str = "activated" if target_user.is_active else "deactivated"
    log_audit_action(
        action_type=AuditLog.ActionType.USER_STATUS,
        module="ACCOUNTS",
        description=f"User '{target_user.username}' was {status_str}.",
        user=request.user,
        record_id=target_user.id,
        record_repr=target_user.username,
        request=request,
    )
    messages.success(request, f"User '{target_user.username}' has been {status_str}.")
    return redirect("accounts:user_list")


# ==============================================================================
# PASSWORD MANAGEMENT
# ==============================================================================
@login_required
def password_change_view(request):
    """
    Allows authenticated users to securely update their own password.
    Updates the session auth hash to maintain active login.
    """
    if request.method == "POST":
        form = CustomPasswordChangeForm(user=request.user, data=request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, "Your password was changed successfully.")
            return redirect("accounts:password_change_done")
    else:
        form = CustomPasswordChangeForm(user=request.user)

    context = {
        "form": form,
        "page_title": "Change Password",
        "dashboard_title": "Change Account Password",
        "description": "Update your credentials securely to protect your municipal console session.",
    }
    return render(request, "accounts/password_change.html", context)


@login_required
def password_change_done_view(request):
    """
    Confirmation screen after successful password update.
    """
    context = {
        "page_title": "Password Changed",
        "dashboard_title": "Password Updated",
        "description": "Your account password has been successfully updated.",
    }
    return render(request, "accounts/password_change_done.html", context)


# ==============================================================================
# COMMON TOPBAR TARGETS: PROFILE & SETTINGS
# ==============================================================================
@login_required
def profile_view(request):
    """
    Renders the authenticated user's account and role profile.
    """
    context = {
        "user_obj": request.user,
        "page_title": "User Profile",
    }
    return render(request, "accounts/profile.html", context)


@login_required
def profile_edit_view(request):
    """
    Lets the signed-in user update their own name and email address.
    """
    if request.method == "POST":
        form = ProfileEditForm(request.POST, instance=request.user)
        if form.is_valid():
            updated = form.save()
            log_audit_action(
                action_type=AuditLog.ActionType.USER_UPDATE,
                module="ACCOUNTS",
                description=f"User '{updated.username}' updated their own profile details.",
                user=updated,
                record_id=updated.id,
                record_repr=updated.username,
                request=request,
            )
            messages.success(request, "Your profile has been updated.")
            return redirect("accounts:profile")
    else:
        form = ProfileEditForm(instance=request.user)

    return render(
        request,
        "accounts/profile_edit.html",
        {"form": form, "page_title": "Edit Profile"},
    )


