"""
UrbanVerse - Core Views
Phase 4: Municipal Cities, Departments, Audit Logs, In-App Notifications,
and Application Shell Infrastructure.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponseNotAllowed
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, Count, Sum
from django.utils.dateparse import parse_date

from accounts.permissions import admin_required, render_access_denied, user_has_role
from accounts.models import User
from .models import City, Department, AuditLog, Notification
from .forms import CityForm, DepartmentForm, DepartmentAssignMemberForm
from .services import log_audit_action, create_notification


# ---------------------------------------------------------------------------
# Public & System Endpoints
# ---------------------------------------------------------------------------


def home_view(request):
    """
    Renders the UrbanVerse high-fidelity 3D procedural landing page with
    hero visuals, statistics, workspaces, and falling autumn leaves animation.
    """
    stats = [
        {"value": "50", "suffix": "+", "label": "Cities", "sub": "Smart Municipalities"},
        {"value": "1200", "suffix": "+", "label": "Users", "sub": "Active Across Roles"},
        {"value": "300", "suffix": "+", "label": "Urban Projects", "sub": "Sustainable Initiatives"},
        {"value": "100", "suffix": "+", "label": "Datasets", "sub": "Civic & Sensor Streams"},
        {"value": "8", "suffix": "", "label": "Urban Domains", "sub": "Transit, Energy, Waste"},
        {"value": "4", "suffix": "", "label": "Role Workspaces", "sub": "Tailored Collaboration"},
    ]

    workspaces = [
        {
            "role": "Administrator",
            "theme": "lavender",
            "accent": "#7C3AED",
            "desc": "Manage users, cities, projects, departments, and platform operations with enterprise governance.",
            "link": "/dashboard/admin/",
            "icon": "shield-check",
            "badge": "Admin Workspace",
            "features": ["User & Role Permissions", "Municipal Jurisdictions", "Platform Audit Logs"],
        },
        {
            "role": "Government Planner",
            "theme": "sky",
            "accent": "#0284C7",
            "desc": "Plan city development, infrastructure, and sustainable urban projects with 10-section AI assistance.",
            "link": "/dashboard/planner/",
            "icon": "map",
            "badge": "Planner Workspace",
            "features": ["Master City Layouts", "Zoning Optimization", "Proposal Formulations"],
        },
        {
            "role": "Urban Analyst",
            "theme": "mint",
            "accent": "#059669",
            "desc": "Work with urban datasets, run analytics, and generate AI-driven predictive insights and diagnostics.",
            "link": "/dashboard/analyst/",
            "icon": "bar-chart-3",
            "badge": "Analyst Workspace",
            "features": ["Data Quality Audits", "Non-Destructive Cleaning", "Predictive Diagnostics"],
        },
        {
            "role": "Public Viewer",
            "theme": "peach",
            "accent": "#EA580C",
            "desc": "Explore city projects, analytics, and sustainability initiatives with full public transparency (open access).",
            "link": "/dashboard/viewer/",
            "icon": "eye",
            "badge": "Viewer Workspace",
            "features": ["Approved Projects Catalog", "Civic Sustainability Targets", "Open Indicators"],
        },
    ]

    features = [
        {
            "title": "Smart City Planning",
            "desc": "AI-assisted master planning, zoning optimization, and multi-modal transit corridor simulations.",
            "icon": "building-2",
        },
        {
            "title": "Unified Data Hub",
            "desc": "Ingest, validate, and clean municipal sensor streams across transportation, energy, and water grids.",
            "icon": "database",
        },
        {
            "title": "Generative AI Engine",
            "desc": "Synthesize comprehensive 10-section proposals, anomaly diagnostics, and evidence-based policy briefs.",
            "icon": "sparkles",
        },
        {
            "title": "Sustainability & Resilience",
            "desc": "Track carbon abatement curves, renewable energy transition targets, and climate resilience buffers.",
            "icon": "leaf",
        },
        {
            "title": "Advanced Analytics",
            "desc": "Real-time indicators, spatial density calculations, traffic speed indices, and interactive charts.",
            "icon": "trending-up",
        },
        {
            "title": "Secure & Role-Based",
            "desc": "Strict RBAC boundaries, immutable audit trails, and isolated workspaces ensuring municipal compliance.",
            "icon": "shield",
        },
    ]

    context = {
        "page_title": "UrbanVerse – AI-Powered Smart City Planning",
        "stats": stats,
        "workspaces": workspaces,
        "features": features,
    }
    return render(request, "core/index.html", context)


index_view = home_view


def role_redirect_view(request):
    """
    Central role redirector mapping user roles to dedicated module dashboard URLs.
    """
    if not request.user.is_authenticated:
        return redirect("core:login")
    role = getattr(request.user, "role", "VIEWER")
    if role == "ADMIN":
        return redirect("accounts:admin_dashboard")
    elif role == "PLANNER":
        return redirect("accounts:planner_dashboard")
    elif role == "ANALYST":
        return redirect("accounts:analyst_dashboard")
    return redirect("accounts:viewer_dashboard")


def login_view(request):
    """
    Landing & standalone login view with 3D logo landing animation,
    faint green/teal floating particles, and demo account quick-fill.
    """
    from django.contrib.auth import authenticate, login
    if request.user.is_authenticated:
        return role_redirect_view(request)

    # Check for one-time logout animation trigger
    next_url = request.GET.get("next") or request.POST.get("next") or ""
    is_logged_out_query = request.GET.get("logged_out") == "1"
    has_one_time_flag = request.session.pop("logged_out", False)
    play_full_intro = is_logged_out_query and has_one_time_flag

    from .forms import LoginForm
    from django.utils.http import url_has_allowed_host_and_scheme
    if request.method == "POST":
        form = LoginForm(request.POST)
        if form.is_valid():
            ident = form.cleaned_data["email"].strip()
            password = form.cleaned_data["password"]

            # Support login by username or email
            user = authenticate(request, username=ident, password=password)
            if user is None and "@" in ident:
                try:
                    user_obj = User.objects.get(email__iexact=ident)
                    user = authenticate(request, username=user_obj.username, password=password)
                except User.DoesNotExist:
                    user = None

            if user is not None:
                if user.is_active:
                    login(request, user)
                    log_audit_action(
                        action_type="LOGIN",
                        module="SECURITY",
                        description=f"User '{user.username}' successfully authenticated into {user.get_role_display()} workspace.",
                        user=user,
                        request=request,
                    )
                    messages.success(request, f"Welcome to UrbanVerse, {user.first_name or user.username}!")
                    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                        return redirect(next_url)
                    return role_redirect_view(request)
                else:
                    messages.error(request, "This account has been deactivated. Please contact an administrator.")
            else:
                messages.error(request, "Invalid username/email or password.")
    else:
        form = LoginForm()

    context = {
        "form": form,
        "next": next_url,
        "play_full_intro": play_full_intro,
    }
    return render(request, "core/login.html", context)


def register_view(request):
    """
    Landing & standalone user self-service registration view with falling autumn leaves.
    """
    from django.contrib.auth import login
    if request.user.is_authenticated:
        return role_redirect_view(request)

    from .forms import RegisterForm
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data["email"].strip().lower()
            password = form.cleaned_data["password"]
            role = form.cleaned_data["role"]
            full_name = form.cleaned_data["full_name"].strip()

            parts = full_name.split(" ", 1)
            first_name = parts[0]
            last_name = parts[1] if len(parts) > 1 else ""

            # Ensure unique username
            base_username = email.split("@")[0]
            username = base_username
            counter = 1
            while User.objects.filter(username=username).exists():
                username = f"{base_username}_{counter}"
                counter += 1

            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                role=role,
                first_name=first_name,
                last_name=last_name,
            )
            login(request, user)
            messages.success(request, f"Welcome to UrbanVerse, {user.first_name or user.username}!")
            return role_redirect_view(request)
    else:
        form = RegisterForm()

    return render(request, "core/register.html", {"form": form})


def logout_view(request):
    """
    Terminates the authenticated session and redirects to /login/?logged_out=1.
    Sets a one-time session flag so that the 3D logo landing animation plays
    only once and not on page refresh.
    """
    from django.contrib.auth import logout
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
    return redirect("/login/?logged_out=1")



def health_check(request):
    """
    Health check endpoint to verify that the UrbanVerse backend service is running.
    """
    return JsonResponse(
        {
            "status": "success",
            "application": "UrbanVerse",
            "message": "UrbanVerse backend is running",
        }
    )


# ---------------------------------------------------------------------------
# In-App Notifications Center
# ---------------------------------------------------------------------------

@login_required
def notifications_view(request):
    """
    Common Topbar Target: Full Notifications Center interface.
    """
    filter_type = request.GET.get("filter", "all")
    qs = Notification.objects.filter(recipient=request.user)

    if filter_type == "unread":
        qs = qs.filter(is_read=False)

    paginator = Paginator(qs, 15)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    unread_total = Notification.objects.filter(recipient=request.user, is_read=False).count()

    context = {
        "page_title": "Notifications Center",
        "description": "Real-time system notices, project approvals, and platform alerts.",
        "notifications": page_obj,
        "page_obj": page_obj,
        "filter_type": filter_type,
        "unread_total": unread_total,
    }
    return render(request, "core/notifications.html", context)


@login_required
def notification_mark_read_view(request):
    """
    Marks a single notification or all user notifications as read.
    """
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])

    notif_id = request.POST.get("notification_id")
    mark_all = request.POST.get("mark_all")

    if mark_all:
        Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
        messages.success(request, "All notifications marked as read.")
    elif notif_id:
        notif = get_object_or_404(Notification, id=notif_id, recipient=request.user)
        notif.is_read = True
        notif.save(update_fields=["is_read"])
        messages.success(request, "Notification marked as read.")

    return redirect("core:notifications")


# ---------------------------------------------------------------------------
# Cities Management Module (Admin)
# ---------------------------------------------------------------------------

@admin_required
def city_list_view(request):
    """
    Lists municipal cities with search, status filters, and pagination.
    """
    search_query = request.GET.get("q", "").strip()
    status_filter = request.GET.get("status", "").strip()
    active_filter = request.GET.get("active", "").strip()

    qs = City.objects.annotate(
        projects_count=Count("projects", distinct=True),
        departments_count=Count("departments", distinct=True),
    ).order_by("name")

    if search_query:
        qs = qs.filter(
            Q(name__icontains=search_query)
            | Q(state__icontains=search_query)
            | Q(country__icontains=search_query)
        )

    if status_filter:
        qs = qs.filter(development_status=status_filter)

    if active_filter in ("true", "1"):
        qs = qs.filter(is_active=True)
    elif active_filter in ("false", "0"):
        qs = qs.filter(is_active=False)

    paginator = Paginator(qs, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {
        "page_title": "Cities Management",
        "cities": page_obj,
        "page_obj": page_obj,
        "search_query": search_query,
        "status_filter": status_filter,
        "active_filter": active_filter,
        "status_choices": City.DevelopmentStatus.choices,
        "total_count": qs.count(),
    }
    return render(request, "core/city_list.html", context)


@admin_required
def city_create_view(request):
    """
    Creates a new municipal city jurisdiction.
    """
    if request.method == "POST":
        form = CityForm(request.POST)
        if form.is_valid():
            city = form.save(commit=False)
            city.created_by = request.user
            city.updated_by = request.user
            city.save()

            log_audit_action(
                action_type=AuditLog.ActionType.CITY_CREATE,
                module="CITIES",
                description=f"Created municipal city '{city.name}, {city.state}' (Status: {city.development_status}).",
                user=request.user,
                record_id=city.id,
                record_repr=str(city),
                request=request,
            )

            messages.success(request, f"City '{city.name}' created successfully.")
            return redirect("core:city_detail", pk=city.pk)
    else:
        form = CityForm()

    context = {
        "page_title": "Add New City",
        "form": form,
        "is_create": True,
    }
    return render(request, "core/city_form.html", context)


@admin_required
def city_edit_view(request, pk):
    """
    Updates an existing municipal city jurisdiction.
    """
    city = get_object_or_404(City, pk=pk)

    if request.method == "POST":
        form = CityForm(request.POST, instance=city)
        if form.is_valid():
            city = form.save(commit=False)
            city.updated_by = request.user
            city.save()

            log_audit_action(
                action_type=AuditLog.ActionType.CITY_UPDATE,
                module="CITIES",
                description=f"Updated details for city '{city.name}'.",
                user=request.user,
                record_id=city.id,
                record_repr=str(city),
                request=request,
            )

            messages.success(request, f"City '{city.name}' updated successfully.")
            return redirect("core:city_detail", pk=city.pk)
    else:
        form = CityForm(instance=city)

    context = {
        "page_title": f"Edit City: {city.name}",
        "city": city,
        "form": form,
        "is_create": False,
    }
    return render(request, "core/city_form.html", context)


@admin_required
def city_detail_view(request, pk):
    """
    Displays full details of a city, its municipal departments, and associated projects.
    """
    city = get_object_or_404(
        City.objects.annotate(
            projects_count=Count("projects", distinct=True),
            departments_count=Count("departments", distinct=True),
        ),
        pk=pk,
    )

    departments = city.departments.filter(is_active=True).order_by("name")
    projects = city.projects.select_related("department", "created_by").order_by("-created_at")[:10]

    context = {
        "page_title": f"City Profile: {city.name}",
        "city": city,
        "departments": departments,
        "projects": projects,
    }
    return render(request, "core/city_detail.html", context)


@admin_required
def city_toggle_status_view(request, pk):
    """
    Toggles the active status of a municipal city jurisdiction.
    """
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])

    city = get_object_or_404(City, pk=pk)
    city.is_active = not city.is_active
    city.updated_by = request.user
    city.save(update_fields=["is_active", "updated_by", "updated_at"])

    status_str = "activated" if city.is_active else "deactivated"
    log_audit_action(
        action_type=AuditLog.ActionType.CITY_STATUS,
        module="CITIES",
        description=f"City '{city.name}' was {status_str}.",
        user=request.user,
        record_id=city.id,
        record_repr=str(city),
        request=request,
    )

    messages.success(request, f"City '{city.name}' successfully {status_str}.")
    return redirect("core:city_detail", pk=city.pk)


# ---------------------------------------------------------------------------
# Department Management Module (Admin)
# ---------------------------------------------------------------------------

@admin_required
def department_list_view(request):
    """
    Lists municipal departments with city and active filters.
    """
    search_query = request.GET.get("q", "").strip()
    city_filter = request.GET.get("city", "").strip()
    active_filter = request.GET.get("active", "").strip()

    qs = Department.objects.select_related("city", "head").annotate(
        members_count=Count("members", distinct=True),
        projects_count=Count("projects", distinct=True),
    ).order_by("name")

    if search_query:
        qs = qs.filter(
            Q(name__icontains=search_query)
            | Q(code__icontains=search_query)
            | Q(description__icontains=search_query)
        )

    if city_filter:
        qs = qs.filter(city_id=city_filter)

    if active_filter in ("true", "1"):
        qs = qs.filter(is_active=True)
    elif active_filter in ("false", "0"):
        qs = qs.filter(is_active=False)

    paginator = Paginator(qs, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    cities = City.objects.filter(is_active=True).order_by("name")

    context = {
        "page_title": "Department Management",
        "departments": page_obj,
        "page_obj": page_obj,
        "search_query": search_query,
        "city_filter": city_filter,
        "active_filter": active_filter,
        "cities": cities,
        "total_count": qs.count(),
    }
    return render(request, "core/department_list.html", context)


@admin_required
def department_create_view(request):
    """
    Creates a new municipal department.
    """
    if request.method == "POST":
        form = DepartmentForm(request.POST)
        if form.is_valid():
            department = form.save()

            log_audit_action(
                action_type=AuditLog.ActionType.DEPT_CREATE,
                module="DEPARTMENTS",
                description=f"Created municipal department '{department.name}' ({department.code}).",
                user=request.user,
                record_id=department.id,
                record_repr=str(department),
                request=request,
            )

            messages.success(request, f"Department '{department.name}' created successfully.")
            return redirect("core:department_detail", pk=department.pk)
    else:
        form = DepartmentForm()

    context = {
        "page_title": "Create Department",
        "form": form,
        "is_create": True,
    }
    return render(request, "core/department_form.html", context)


@admin_required
def department_edit_view(request, pk):
    """
    Edits an existing municipal department.
    """
    department = get_object_or_404(Department, pk=pk)

    if request.method == "POST":
        form = DepartmentForm(request.POST, instance=department)
        if form.is_valid():
            department = form.save()

            log_audit_action(
                action_type=AuditLog.ActionType.DEPT_UPDATE,
                module="DEPARTMENTS",
                description=f"Updated details for department '{department.name}' ({department.code}).",
                user=request.user,
                record_id=department.id,
                record_repr=str(department),
                request=request,
            )

            messages.success(request, f"Department '{department.name}' updated successfully.")
            return redirect("core:department_detail", pk=department.pk)
    else:
        form = DepartmentForm(instance=department)

    context = {
        "page_title": f"Edit Department: {department.name}",
        "department": department,
        "form": form,
        "is_create": False,
    }
    return render(request, "core/department_form.html", context)


@admin_required
def department_detail_view(request, pk):
    """
    Shows department details, member roster, and projects.
    """
    department = get_object_or_404(
        Department.objects.select_related("city", "head").annotate(
            members_count=Count("members", distinct=True),
            projects_count=Count("projects", distinct=True),
        ),
        pk=pk,
    )

    members = department.members.filter(is_active=True).order_by("username")
    projects = department.projects.select_related("city", "created_by").order_by("-created_at")[:10]
    assign_form = DepartmentAssignMemberForm()

    context = {
        "page_title": f"Department: {department.name}",
        "department": department,
        "members": members,
        "projects": projects,
        "assign_form": assign_form,
    }
    return render(request, "core/department_detail.html", context)


@admin_required
def department_assign_member_view(request, pk):
    """
    Adds or removes a personnel member from a department.
    """
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])

    department = get_object_or_404(Department, pk=pk)
    action = request.POST.get("action", "add")
    user_id = request.POST.get("user")

    target_user = get_object_or_404(User, pk=user_id)

    if action == "add":
        department.members.add(target_user)
        log_audit_action(
            action_type=AuditLog.ActionType.DEPT_MEMBERS,
            module="DEPARTMENTS",
            description=f"Assigned user '{target_user.username}' to department '{department.name}'.",
            user=request.user,
            record_id=department.id,
            record_repr=str(department),
            request=request,
        )
        create_notification(
            recipient=target_user,
            actor=request.user,
            title="Department Assignment",
            message=f"You have been assigned to the {department.name} department.",
            notification_type=Notification.NotificationType.INFO,
        )
        messages.success(request, f"Assigned {target_user.username} to {department.name}.")

    elif action == "remove":
        department.members.remove(target_user)
        log_audit_action(
            action_type=AuditLog.ActionType.DEPT_MEMBERS,
            module="DEPARTMENTS",
            description=f"Removed user '{target_user.username}' from department '{department.name}'.",
            user=request.user,
            record_id=department.id,
            record_repr=str(department),
            request=request,
        )
        messages.info(request, f"Removed {target_user.username} from {department.name}.")

    return redirect("core:department_detail", pk=department.pk)


@admin_required
def department_toggle_status_view(request, pk):
    """
    Toggles the operational status of a municipal department.
    """
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])

    department = get_object_or_404(Department, pk=pk)
    department.is_active = not department.is_active
    department.save(update_fields=["is_active", "updated_at"])

    status_str = "activated" if department.is_active else "deactivated"
    log_audit_action(
        action_type=AuditLog.ActionType.DEPT_STATUS,
        module="DEPARTMENTS",
        description=f"Department '{department.name}' ({department.code}) was {status_str}.",
        user=request.user,
        record_id=department.id,
        record_repr=str(department),
        request=request,
    )

    messages.success(request, f"Department '{department.name}' successfully {status_str}.")
    return redirect("core:department_detail", pk=department.pk)


# ---------------------------------------------------------------------------
# Audit Logs Module (Admin)
# ---------------------------------------------------------------------------

@admin_required
def audit_log_list_view(request):
    """
    Searchable, filterable immutable system audit trail viewer.
    """
    search_query = request.GET.get("q", "").strip()
    action_filter = request.GET.get("action_type", "").strip()
    module_filter = request.GET.get("module", "").strip()
    start_date_str = request.GET.get("start_date", "").strip()
    end_date_str = request.GET.get("end_date", "").strip()

    qs = AuditLog.objects.select_related("user").order_by("-timestamp")

    if search_query:
        qs = qs.filter(
            Q(description__icontains=search_query)
            | Q(record_repr__icontains=search_query)
            | Q(user__username__icontains=search_query)
            | Q(ip_address__icontains=search_query)
        )

    if action_filter:
        qs = qs.filter(action_type=action_filter)

    if module_filter:
        qs = qs.filter(module=module_filter)

    if start_date_str:
        sd = parse_date(start_date_str)
        if sd:
            qs = qs.filter(timestamp__date__gte=sd)

    if end_date_str:
        ed = parse_date(end_date_str)
        if ed:
            qs = qs.filter(timestamp__date__lte=ed)

    paginator = Paginator(qs, 20)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    # Distinct modules for filter dropdown
    available_modules = (
        AuditLog.objects.values_list("module", flat=True)
        .distinct()
        .order_by("module")
    )

    context = {
        "page_title": "System Audit Logs",
        "logs": page_obj,
        "page_obj": page_obj,
        "search_query": search_query,
        "action_filter": action_filter,
        "module_filter": module_filter,
        "start_date": start_date_str,
        "end_date": end_date_str,
        "action_choices": AuditLog.ActionType.choices,
        "available_modules": available_modules,
        "total_count": qs.count(),
    }
    return render(request, "core/audit_log_list.html", context)


# ---------------------------------------------------------------------------
# Module Placeholders for Later Phases (Planner, Analyst, Viewer)
# ---------------------------------------------------------------------------

ROLE_SLUG_PERMISSIONS = {
    "admin": [User.Role.ADMIN],
    "planner": [User.Role.ADMIN, User.Role.PLANNER],
    "analyst": [User.Role.ADMIN, User.Role.ANALYST],
    "viewer": [User.Role.ADMIN, User.Role.PLANNER, User.Role.ANALYST, User.Role.VIEWER],
}

MODULE_METADATA = {
    "cities": {"title": "Cities Management", "phase": "Phase 4", "desc": "Municipal administrative boundaries, wards, and urban GIS metadata."},
    "all-projects": {"title": "All Municipal Projects", "phase": "Phase 4", "desc": "Consolidated catalog of urban initiatives, status tracking, and milestones."},
    "create-project": {"title": "Create Project", "phase": "Phase 4", "desc": "Initiate municipal development, capital works, or zoning project requests."},
    "pending-approval": {"title": "Pending Approval", "phase": "Phase 4", "desc": "Project proposals awaiting commissioner, financial, or council approval."},
    "approved-projects": {"title": "Approved Projects", "phase": "Phase 4", "desc": "Authorized capital and municipal infrastructure plans."},
    "in-progress": {"title": "Projects In Progress", "phase": "Phase 4", "desc": "Active civil works, execution telemetry, and lifecycle updates."},
    "completed-projects": {"title": "Completed Projects", "phase": "Phase 4", "desc": "Delivered municipal infrastructure with completion retrospectives."},
    "rejected-on-hold": {"title": "Rejected / On Hold Projects", "phase": "Phase 4", "desc": "Proposals paused, deferred, or requiring environmental/budget revision."},
    "department-management": {"title": "Department Management", "phase": "Phase 4", "desc": "Municipal agencies, zoning boards, and inter-departmental delegations."},
    "ai-monitoring": {"title": "AI Model Monitoring", "phase": "Phase 9", "desc": "Groq LLM telemetry, token utilization, prompt execution logs, and system health."},
    "reports": {"title": "Municipal Reports", "phase": "Phase 8", "desc": "Automated reporting, PDF/CSV export engine, and compliance filings."},
    "audit-logs": {"title": "System Audit Logs", "phase": "Phase 5", "desc": "Immutable security logs, user activity timestamps, and RBAC enforcement audits."},
    "city-planning": {"title": "City Planning & Zoning", "phase": "Phase 4", "desc": "Master plan development, parcel zoning codes, and land-use simulation."},
    "my-projects": {"title": "My Planning Projects", "phase": "Phase 4", "desc": "Projects assigned to the authenticated planner workspace."},
    "infrastructure-planning": {"title": "Infrastructure Planning", "phase": "Phase 4", "desc": "Transportation, water grids, power distribution, and civic infrastructure models."},
    "ai-planning-assistant": {"title": "AI Planning Assistant", "phase": "Phase 9", "desc": "Generative AI urban design recommendations and compliance assistance."},
    "sustainability": {"title": "Sustainability & Climate", "phase": "Phase 6", "desc": "Carbon footprint benchmarking, green cover indices, and environmental metrics."},
    "dataset-management": {"title": "Dataset Management", "phase": "Phase 4", "desc": "Ingestion of municipal GIS, demographic, traffic, and sensor datasets."},
    "data-validation": {"title": "Data Validation & Hygiene", "phase": "Phase 4", "desc": "Automated pipeline validation, schema checks, and anomaly detection."},
    "urban-analytics": {"title": "Urban Analytics & Forecasting", "phase": "Phase 5", "desc": "Predictive analytics, spatial clustering, and municipal trend computation."},
    "ai-data-insights": {"title": "AI Data Insights", "phase": "Phase 9", "desc": "Generative AI synthesized insights from municipal telemetry datasets."},
    "visualization": {"title": "Geospatial & Metric Visualization", "phase": "Phase 5", "desc": "Interactive maps, zoning layers, and chart telemetry."},
    "sustainability-analytics": {"title": "Sustainability Analytics", "phase": "Phase 6", "desc": "Predictive sustainability modeling, energy benchmarks, and emissions analysis."},
    "city-projects": {"title": "Public City Projects", "phase": "Phase 4", "desc": "Citizen transparency view of authorized public development projects."},
    "ai-recommendations": {"title": "Public AI Recommendations", "phase": "Phase 9", "desc": "Publicly visible generative recommendations for community improvement."},
}


@login_required
def module_placeholder_view(request, role_slug, module_slug):
    """
    Generic, role-protected placeholder view for non-admin sidebar modules.
    """
    allowed_roles = ROLE_SLUG_PERMISSIONS.get(role_slug, [User.Role.ADMIN])
    if not user_has_role(request.user, *allowed_roles):
        return render_access_denied(request, required_roles=allowed_roles)

    meta = MODULE_METADATA.get(
        module_slug,
        {
            "title": module_slug.replace("-", " ").title(),
            "phase": "Future Phase",
            "desc": "This module is slated for development in an upcoming platform release.",
        },
    )

    context = {
        "module_title": meta["title"],
        "target_phase": meta["phase"],
        "description": meta["desc"],
        "role_slug": role_slug,
        "module_slug": module_slug,
        "page_title": meta["title"],
        "active_nav": module_slug,
    }
    return render(request, "core/module_placeholder.html", context)