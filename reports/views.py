"""
UrbanVerse - Reports Views
Phase 4: Administrative Reporting Engine, Metric Aggregations, and CSV Data Export.
"""

import csv
import os
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, HttpResponseBadRequest, HttpResponseNotAllowed
from django.contrib import messages
from django.db.models import Count, Sum, Avg, Q
from django.utils import timezone
from django.utils.dateparse import parse_date

from accounts.permissions import (
    admin_required,
    planner_required,
    analyst_required,
    viewer_required,
    render_access_denied,
)
from accounts.models import User
from core.models import City, Department, AuditLog
from core.services import log_audit_action
from planning.models import (
    Project,
    ProjectMilestone,
    InfrastructureProposal,
    SustainabilityInitiative,
)
from datahub.models import Dataset, DataValidationReport
from analytics.models import AnalyticsModelRun, DataInsight
from .models import ReportExportLog, PublishedReport
from .forms import PublishedReportForm


@admin_required
def admin_reports_dashboard_view(request):
    """
    Consolidated administrative reports center providing real-time platform statistics,
    budget breakdowns, and lifecycle metrics across all municipal subsystems.
    """
    city_filter = request.GET.get("city", "").strip()
    category_filter = request.GET.get("category", "").strip()
    status_filter = request.GET.get("status", "").strip()
    start_date_str = request.GET.get("start_date", "").strip()
    end_date_str = request.GET.get("end_date", "").strip()

    # Filtered Projects Queryset
    projects_qs = Project.objects.select_related("city", "department")

    if city_filter:
        projects_qs = projects_qs.filter(city_id=city_filter)
    if category_filter:
        projects_qs = projects_qs.filter(category=category_filter)
    if status_filter:
        projects_qs = projects_qs.filter(status=status_filter)
    if start_date_str:
        sd = parse_date(start_date_str)
        if sd:
            projects_qs = projects_qs.filter(created_at__date__gte=sd)
    if end_date_str:
        ed = parse_date(end_date_str)
        if ed:
            projects_qs = projects_qs.filter(created_at__date__lte=ed)

    # High-level Metrics
    total_projects = projects_qs.count()
    total_budget = projects_qs.aggregate(total=Sum("budget"))["total"] or 0
    approved_projects_count = projects_qs.filter(status=Project.Status.APPROVED).count()
    pending_projects_count = projects_qs.filter(status=Project.Status.PENDING_REVIEW).count()
    rejected_projects_count = projects_qs.filter(status=Project.Status.REJECTED).count()

    total_cities = City.objects.count()
    active_cities = City.objects.filter(is_active=True).count()
    total_departments = Department.objects.count()
    total_users = User.objects.count()
    active_users = User.objects.filter(is_active=True).count()

    # Aggregations for Reports
    projects_by_status = (
        projects_qs.values("status")
        .annotate(count=Count("id"), total_budget=Sum("budget"))
        .order_by("-count")
    )

    projects_by_category = (
        projects_qs.values("category")
        .annotate(count=Count("id"), total_budget=Sum("budget"))
        .order_by("-total_budget")
    )

    users_by_role = (
        User.objects.values("role")
        .annotate(count=Count("id"))
        .order_by("-count")
    )

    cities_summary = (
        City.objects.annotate(
            proj_count=Count("projects", distinct=True),
            dept_count=Count("departments", distinct=True),
        )
        .order_by("-proj_count")[:10]
    )

    departments_summary = (
        Department.objects.select_related("city")
        .annotate(
            members_count=Count("members", distinct=True),
            proj_count=Count("projects", distinct=True),
        )
        .order_by("-proj_count")[:10]
    )

    cities = City.objects.filter(is_active=True).order_by("name")

    context = {
        "page_title": "Municipal Administrative Reports",
        "total_projects": total_projects,
        "total_budget": total_budget,
        "approved_projects_count": approved_projects_count,
        "pending_projects_count": pending_projects_count,
        "rejected_projects_count": rejected_projects_count,
        "total_cities": total_cities,
        "active_cities": active_cities,
        "total_departments": total_departments,
        "total_users": total_users,
        "active_users": active_users,
        "projects_by_status": projects_by_status,
        "projects_by_category": projects_by_category,
        "users_by_role": users_by_role,
        "cities_summary": cities_summary,
        "departments_summary": departments_summary,
        "cities": cities,
        "city_filter": city_filter,
        "category_filter": category_filter,
        "status_filter": status_filter,
        "start_date": start_date_str,
        "end_date": end_date_str,
        "category_choices": Project.Category.choices,
        "status_choices": Project.Status.choices,
    }
    return render(request, "reports/admin_reports.html", context)


@admin_required
def admin_report_export_csv_view(request):
    """
    Generates and downloads dynamic CSV reports with audit logging and export tracking.
    """
    export_type = request.GET.get("type", "projects").strip().lower()
    timestamp_str = timezone.now().strftime("%Y%m%d_%H%M%S")
    response = HttpResponse(content_type="text/csv")

    if export_type == "projects":
        filename = f"urbanverse_projects_{timestamp_str}.csv"
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        writer = csv.writer(response)
        writer.writerow([
            "Project Code",
            "Title",
            "City",
            "Department",
            "Category",
            "Status",
            "Priority",
            "Budget",
            "Start Date",
            "End Date",
            "Created By",
            "Created At",
        ])

        qs = Project.objects.select_related("city", "department", "created_by").order_by("-created_at")
        count = 0
        for p in qs:
            writer.writerow([
                p.code,
                p.title,
                p.city.name if p.city else "",
                p.department.name if p.department else "",
                p.get_category_display(),
                p.get_status_display(),
                p.get_priority_display(),
                f"{p.budget:.2f}",
                p.start_date.isoformat() if p.start_date else "",
                p.end_date.isoformat() if p.end_date else "",
                p.created_by.username if p.created_by else "System",
                p.created_at.strftime("%Y-%m-%d %H:%M"),
            ])
            count += 1

        report_enum = ReportExportLog.ReportType.PROJECTS

    elif export_type == "cities":
        filename = f"urbanverse_cities_{timestamp_str}.csv"
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        writer = csv.writer(response)
        writer.writerow([
            "City ID",
            "City Name",
            "State",
            "Country",
            "Population",
            "Geographic Area (sq km)",
            "Development Status",
            "Active",
            "Projects Count",
        ])

        qs = City.objects.annotate(proj_count=Count("projects")).order_by("name")
        count = 0
        for c in qs:
            writer.writerow([
                c.id,
                c.name,
                c.state,
                c.country,
                c.population,
                f"{c.geographic_area:.2f}",
                c.get_development_status_display(),
                "Yes" if c.is_active else "No",
                c.proj_count,
            ])
            count += 1

        report_enum = ReportExportLog.ReportType.CITIES

    elif export_type == "departments":
        filename = f"urbanverse_departments_{timestamp_str}.csv"
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        writer = csv.writer(response)
        writer.writerow([
            "Code",
            "Department Name",
            "City",
            "Head",
            "Members Count",
            "Projects Count",
            "Active",
        ])

        qs = Department.objects.select_related("city", "head").annotate(
            m_count=Count("members", distinct=True),
            p_count=Count("projects", distinct=True),
        ).order_by("name")
        count = 0
        for d in qs:
            writer.writerow([
                d.code,
                d.name,
                d.city.name if d.city else "All Cities",
                d.head.username if d.head else "None",
                d.m_count,
                d.p_count,
                "Yes" if d.is_active else "No",
            ])
            count += 1

        report_enum = ReportExportLog.ReportType.DEPARTMENTS

    elif export_type == "users":
        filename = f"urbanverse_users_{timestamp_str}.csv"
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        writer = csv.writer(response)
        writer.writerow([
            "Username",
            "Full Name",
            "Email",
            "Role",
            "Active",
            "Date Joined",
            "Last Login",
        ])

        qs = User.objects.all().order_by("username")
        count = 0
        for u in qs:
            writer.writerow([
                u.username,
                u.get_full_name() or u.username,
                u.email,
                u.get_role_display(),
                "Yes" if u.is_active else "No",
                u.date_joined.strftime("%Y-%m-%d %H:%M") if u.date_joined else "",
                u.last_login.strftime("%Y-%m-%d %H:%M") if u.last_login else "Never",
            ])
            count += 1

        report_enum = ReportExportLog.ReportType.USERS

    elif export_type == "budget":
        filename = f"urbanverse_budget_{timestamp_str}.csv"
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        writer = csv.writer(response)
        writer.writerow([
            "City",
            "Category",
            "Total Budget",
            "Projects Count",
        ])

        qs = (
            Project.objects.values("city__name", "category")
            .annotate(total_budget=Sum("budget"), p_count=Count("id"))
            .order_by("city__name", "category")
        )
        count = 0
        for row in qs:
            writer.writerow([
                row["city__name"] or "Unassigned",
                row["category"],
                f"{row['total_budget']:.2f}",
                row["p_count"],
            ])
            count += 1

        report_enum = ReportExportLog.ReportType.BUDGET

    else:
        return HttpResponseBadRequest("Invalid export type specified.")

    # Record export log & audit trail
    ReportExportLog.objects.create(
        user=request.user,
        report_type=report_enum,
        format="CSV",
        records_exported=count,
    )

    log_audit_action(
        action_type=AuditLog.ActionType.REPORT_EXPORT,
        module="REPORTS",
        description=f"Exported '{export_type.upper()}' report containing {count} records in CSV format.",
        user=request.user,
        record_repr=filename,
        request=request,
    )

    return response


# ==============================================================================
# PHASE 5: GOVERNMENT PLANNER REPORTS & CSV EXPORT
# ==============================================================================

@planner_required
def planner_reports_view(request):
    """
    Planner Reports Dashboard: Provides analytical breakdowns for the authenticated
    Planner's project portfolio, infrastructure proposals, and sustainability targets.
    Excludes private drafts of other Planners.
    """
    city_filter = request.GET.get("city", "").strip()
    category_filter = request.GET.get("category", "").strip()
    status_filter = request.GET.get("status", "").strip()
    start_date_str = request.GET.get("start_date", "").strip()
    end_date_str = request.GET.get("end_date", "").strip()

    # Scope projects strictly to authenticated planner
    my_projects = Project.objects.filter(
        Q(created_by=request.user) | Q(lead_planner=request.user)
    ).select_related("city", "department")

    if city_filter:
        my_projects = my_projects.filter(city_id=city_filter)
    if category_filter:
        my_projects = my_projects.filter(category=category_filter)
    if status_filter:
        my_projects = my_projects.filter(status=status_filter)
    if start_date_str:
        sd = parse_date(start_date_str)
        if sd:
            my_projects = my_projects.filter(created_at__date__gte=sd)
    if end_date_str:
        ed = parse_date(end_date_str)
        if ed:
            my_projects = my_projects.filter(created_at__date__lte=ed)

    # Aggregations
    total_projects = my_projects.count()
    total_budget = my_projects.aggregate(total=Sum("budget"))["total"] or 0
    approved_count = my_projects.filter(status=Project.Status.APPROVED).count()
    pending_count = my_projects.filter(status=Project.Status.PENDING_REVIEW).count()
    in_progress_count = my_projects.filter(status=Project.Status.IN_PROGRESS).count()
    completed_count = my_projects.filter(status=Project.Status.COMPLETED).count()

    # Infrastructure proposals authored by planner
    my_infra = InfrastructureProposal.objects.filter(created_by=request.user)
    total_infra = my_infra.count()
    total_infra_budget = my_infra.aggregate(total=Sum("estimated_budget"))["total"] or 0

    # Sustainability initiatives authored by planner
    my_sustain = SustainabilityInitiative.objects.filter(created_by=request.user)
    total_sustain = my_sustain.count()

    # Milestones for planner's projects
    my_milestones = ProjectMilestone.objects.filter(project__in=my_projects)
    total_milestones = my_milestones.count()
    completed_milestones = my_milestones.filter(is_completed=True).count()

    # Breakdown by Status
    status_breakdown = (
        my_projects.values("status")
        .annotate(count=Count("id"), total_budget=Sum("budget"))
        .order_by("-count")
    )

    # Breakdown by Category
    category_breakdown = (
        my_projects.values("category")
        .annotate(count=Count("id"), total_budget=Sum("budget"))
        .order_by("-total_budget")
    )

    cities = City.objects.filter(is_active=True).order_by("name")

    context = {
        "page_title": "Planner Portfolio Reports",
        "total_projects": total_projects,
        "total_budget": total_budget,
        "approved_count": approved_count,
        "pending_count": pending_count,
        "in_progress_count": in_progress_count,
        "completed_count": completed_count,
        "total_infra": total_infra,
        "total_infra_budget": total_infra_budget,
        "total_sustain": total_sustain,
        "total_milestones": total_milestones,
        "completed_milestones": completed_milestones,
        "status_breakdown": status_breakdown,
        "category_breakdown": category_breakdown,
        "cities": cities,
        "city_filter": city_filter,
        "category_filter": category_filter,
        "status_filter": status_filter,
        "start_date": start_date_str,
        "end_date": end_date_str,
        "category_choices": Project.Category.choices,
        "status_choices": Project.Status.choices,
    }
    return render(request, "reports/planner_reports.html", context)


@planner_required
def planner_reports_export_csv_view(request):
    """
    Exports CSV reports for the authenticated Planner.
    Strictly prevents Planners from exporting private drafts of other planners.
    """
    export_type = request.GET.get("type", "my_projects").strip().lower()
    timestamp_str = timezone.now().strftime("%Y%m%d_%H%M%S")
    response = HttpResponse(content_type="text/csv")

    if export_type == "my_projects":
        filename = f"planner_projects_{timestamp_str}.csv"
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        writer = csv.writer(response)
        writer.writerow([
            "Project Code",
            "Title",
            "City",
            "Category",
            "Status",
            "Priority",
            "Budget",
            "Progress %",
            "Start Date",
            "End Date",
            "Created At",
        ])

        qs = Project.objects.filter(
            Q(created_by=request.user) | Q(lead_planner=request.user)
        ).select_related("city").order_by("-created_at")

        count = 0
        for p in qs:
            writer.writerow([
                p.code,
                p.title,
                p.city.name if p.city else "",
                p.get_category_display(),
                p.get_status_display(),
                p.get_priority_display(),
                f"{p.budget:.2f}",
                f"{p.progress_percentage}%",
                p.start_date.isoformat() if p.start_date else "",
                p.end_date.isoformat() if p.end_date else "",
                p.created_at.strftime("%Y-%m-%d %H:%M"),
            ])
            count += 1

    elif export_type == "infrastructure":
        filename = f"planner_infrastructure_{timestamp_str}.csv"
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        writer = csv.writer(response)
        writer.writerow([
            "Title",
            "City",
            "Category",
            "Estimated Budget",
            "Status",
            "Requirements",
            "Expected Outcomes",
            "Created At",
        ])

        qs = InfrastructureProposal.objects.filter(
            created_by=request.user
        ).select_related("city").order_by("-created_at")

        count = 0
        for i in qs:
            writer.writerow([
                i.title,
                i.city.name,
                i.get_category_display(),
                f"{i.estimated_budget:.2f}",
                i.get_status_display(),
                i.requirements,
                i.expected_outcomes,
                i.created_at.strftime("%Y-%m-%d %H:%M"),
            ])
            count += 1

    elif export_type == "sustainability":
        filename = f"planner_sustainability_{timestamp_str}.csv"
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        writer = csv.writer(response)
        writer.writerow([
            "Title",
            "City",
            "Focus Area",
            "Status",
            "Targets",
            "Expected Benefits",
            "Created At",
        ])

        qs = SustainabilityInitiative.objects.filter(
            created_by=request.user
        ).select_related("city").order_by("-created_at")

        count = 0
        for s in qs:
            writer.writerow([
                s.title,
                s.city.name,
                s.get_focus_area_display(),
                s.get_status_display(),
                s.targets,
                s.expected_benefits,
                s.created_at.strftime("%Y-%m-%d %H:%M"),
            ])
            count += 1

    elif export_type == "milestones":
        filename = f"planner_milestones_{timestamp_str}.csv"
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        writer = csv.writer(response)
        writer.writerow([
            "Project Code",
            "Project Title",
            "Milestone Title",
            "Target Date",
            "Completed",
            "Completed At",
        ])

        my_projects = Project.objects.filter(
            Q(created_by=request.user) | Q(lead_planner=request.user)
        )
        qs = ProjectMilestone.objects.filter(
            project__in=my_projects
        ).select_related("project").order_by("project", "order")

        count = 0
        for m in qs:
            writer.writerow([
                m.project.code,
                m.project.title,
                m.title,
                m.target_date.isoformat() if m.target_date else "",
                "Yes" if m.is_completed else "No",
                m.completed_at.strftime("%Y-%m-%d %H:%M") if m.completed_at else "",
            ])
            count += 1

    else:
        return HttpResponseBadRequest("Invalid export type specified.")

    # Record export log
    ReportExportLog.objects.create(
        user=request.user,
        report_type=ReportExportLog.ReportType.PROJECTS,
        format="CSV",
        records_exported=count,
    )

    return response


# ------------------------------------------------------------------------------
# Phase 6: Urban Analyst Reports Views
# ------------------------------------------------------------------------------

@analyst_required
def analyst_reports_view(request):
    """
    Analyst Reporting Hub:
    Comprehensive analytics breakdowns across data ingestion, quality audits,
    domain models, and AI insights.
    """
    city_filter = request.GET.get("city", "").strip()
    category_filter = request.GET.get("category", "").strip()

    datasets_qs = Dataset.objects.select_related("city", "uploaded_by").order_by("-created_at")
    analytics_qs = AnalyticsModelRun.objects.select_related("dataset", "city").order_by("-created_at")
    insights_qs = DataInsight.objects.select_related("dataset").order_by("-created_at")

    if city_filter:
        datasets_qs = datasets_qs.filter(city_id=city_filter)
        analytics_qs = analytics_qs.filter(city_id=city_filter)

    if category_filter:
        datasets_qs = datasets_qs.filter(category=category_filter)

    total_datasets = datasets_qs.count()
    total_records = datasets_qs.aggregate(total=Sum("row_count"))["total"] or 0
    total_runs = analytics_qs.count()
    total_insights = insights_qs.count()

    # Category and Domain breakdowns
    category_breakdown = (
        datasets_qs.values("category")
        .annotate(count=Count("id"), total_rows=Sum("row_count"))
        .order_by("-count")
    )
    domain_breakdown = (
        analytics_qs.values("domain")
        .annotate(count=Count("id"))
        .order_by("-count")
    )

    cities = City.objects.filter(is_active=True).order_by("name")

    context = {
        "page_title": "Urban Analyst Reports Center",
        "total_datasets": total_datasets,
        "total_records": total_records,
        "total_runs": total_runs,
        "total_insights": total_insights,
        "category_breakdown": category_breakdown,
        "domain_breakdown": domain_breakdown,
        "datasets": datasets_qs[:10],
        "analytics_runs": analytics_qs[:10],
        "insights": insights_qs[:8],
        "cities": cities,
        "city_filter": city_filter,
        "category_filter": category_filter,
        "category_choices": Dataset.Category.choices,
    }
    return render(request, "reports/analyst_reports.html", context)


@analyst_required
def analyst_reports_export_csv_view(request):
    """
    Exports structured analytical data in CSV format for offline auditing and briefings.
    """
    export_type = request.GET.get("type", "datasets").strip().lower()
    timestamp_str = timezone.now().strftime("%Y%m%d_%H%M%S")
    response = HttpResponse(content_type="text/csv")

    if export_type == "datasets":
        filename = f"analyst_datasets_{timestamp_str}.csv"
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        writer = csv.writer(response)
        writer.writerow([
            "Title", "Category", "City", "Source", "File Type", "Status",
            "Row Count", "Column Count", "Is Public", "Uploaded By", "Created At"
        ])
        qs = Dataset.objects.select_related("city", "uploaded_by").order_by("-created_at")
        count = 0
        for d in qs:
            writer.writerow([
                d.title, d.get_category_display(), d.city.name if d.city else "Universal",
                d.data_source, d.file_type, d.get_status_display(), d.row_count,
                d.column_count, "Yes" if d.is_public else "No",
                d.uploaded_by.username, d.created_at.strftime("%Y-%m-%d %H:%M"),
            ])
            count += 1
        report_enum = ReportExportLog.ReportType.DATASETS

    elif export_type == "validation":
        filename = f"analyst_validation_reports_{timestamp_str}.csv"
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        writer = csv.writer(response)
        writer.writerow([
            "Dataset Title", "Quality Score %", "Total Records", "Valid Records",
            "Invalid Records", "Missing Values", "Duplicate Rows", "Validated By", "Created At"
        ])
        qs = DataValidationReport.objects.select_related("dataset", "validated_by").order_by("-created_at")
        count = 0
        for r in qs:
            writer.writerow([
                r.dataset.title, f"{r.quality_score:.2f}%", r.total_records, r.valid_records,
                r.invalid_records, r.missing_values_count, r.duplicate_rows_count,
                r.validated_by.username, r.created_at.strftime("%Y-%m-%d %H:%M"),
            ])
            count += 1
        report_enum = ReportExportLog.ReportType.VALIDATION

    elif export_type == "analytics":
        filename = f"analyst_analytics_runs_{timestamp_str}.csv"
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        writer = csv.writer(response)
        writer.writerow([
            "Title", "Domain", "Dataset", "City", "Executed By", "Is Published", "Created At"
        ])
        qs = AnalyticsModelRun.objects.select_related("dataset", "city", "executed_by").order_by("-created_at")
        count = 0
        for a in qs:
            writer.writerow([
                a.title, a.get_domain_display(), a.dataset.title, a.city.name if a.city else "Universal",
                a.executed_by.username, "Yes" if a.is_published else "No", a.created_at.strftime("%Y-%m-%d %H:%M"),
            ])
            count += 1
        report_enum = ReportExportLog.ReportType.ANALYTICS

    elif export_type == "insights":
        filename = f"analyst_ai_insights_{timestamp_str}.csv"
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        writer = csv.writer(response)
        writer.writerow([
            "Title", "Type", "Dataset", "Metric Reference", "Description", "Is Published", "Created At"
        ])
        qs = DataInsight.objects.select_related("dataset", "created_by").order_by("-created_at")
        count = 0
        for i in qs:
            writer.writerow([
                i.title, i.get_insight_type_display(), i.dataset.title, i.metric_reference,
                i.description, "Yes" if i.is_published else "No", i.created_at.strftime("%Y-%m-%d %H:%M"),
            ])
            count += 1
        report_enum = ReportExportLog.ReportType.ANALYTICS

    else:
        return HttpResponseBadRequest("Invalid export type specified.")

    ReportExportLog.objects.create(
        user=request.user,
        report_type=report_enum,
        format="CSV",
        records_exported=count,
    )
    return response


# ------------------------------------------------------------------------------
# Phase 7: Public Viewer Reports Views (Read-Only Transparency)
# ------------------------------------------------------------------------------

@viewer_required
def viewer_reports_view(request):
    """
    Public Reports Catalog:
    Citizen access to authorized municipal reports, sustainability briefs,
    and urban development disclosures.
    """
    category_filter = request.GET.get("category", "").strip()
    city_filter = request.GET.get("city", "").strip()
    search_query = request.GET.get("q", "").strip()

    qs = PublishedReport.objects.filter(is_public=True).select_related("city", "published_by").order_by("-created_at")

    if category_filter:
        qs = qs.filter(report_category=category_filter)
    if city_filter:
        qs = qs.filter(city_id=city_filter)
    if search_query:
        qs = qs.filter(
            Q(title__icontains=search_query)
            | Q(summary__icontains=search_query)
        )

    cities = City.objects.filter(is_active=True).order_by("name")

    context = {
        "page_title": "Public Municipal Reports & Bulletins",
        "reports": qs,
        "cities": cities,
        "category_filter": category_filter,
        "city_filter": city_filter,
        "search_query": search_query,
        "categories": PublishedReport.ReportCategory.choices,
        "total_count": qs.count(),
    }
    return render(request, "reports/viewer_reports.html", context)


@viewer_required
def viewer_report_download_view(request, pk):
    """
    Downloads an authorized public report file.
    """
    report = get_object_or_404(PublishedReport, pk=pk, is_public=True)
    if not report.file or not os.path.exists(report.file.path):
        return HttpResponseBadRequest("No document file attached to this public report.")

    from django.http import FileResponse
    return FileResponse(open(report.file.path, "rb"), as_attachment=True, filename=os.path.basename(report.file.name))


# ------------------------------------------------------------------------------
# Publishing Workflow: Administrators and Analysts publish reports for citizens
# ------------------------------------------------------------------------------

def _can_manage_report(user, report):
    """Administrators manage every report; analysts manage the reports they published."""
    return user.is_superuser or user.role == User.Role.ADMIN or report.published_by_id == user.id


@analyst_required
def published_reports_manage_view(request):
    """
    Lists every published report (public and private) for staff management.
    """
    category_filter = request.GET.get("category", "").strip()
    visibility = request.GET.get("visibility", "").strip()

    qs = PublishedReport.objects.select_related("city", "published_by").order_by("-created_at")
    is_admin = request.user.is_superuser or request.user.role == User.Role.ADMIN
    if not is_admin:
        qs = qs.filter(published_by=request.user)
    if category_filter:
        qs = qs.filter(report_category=category_filter)
    if visibility == "public":
        qs = qs.filter(is_public=True)
    elif visibility == "private":
        qs = qs.filter(is_public=False)

    context = {
        "page_title": "Manage Published Reports",
        "reports": qs,
        "categories": PublishedReport.ReportCategory.choices,
        "category_filter": category_filter,
        "visibility": visibility,
        "is_admin_view": is_admin,
    }
    return render(request, "reports/published_reports_manage.html", context)


@analyst_required
def published_report_create_view(request):
    """
    Publishes a new municipal report (optionally with a PDF/CSV/XLSX attachment).
    """
    if request.method == "POST":
        form = PublishedReportForm(request.POST, request.FILES)
        if form.is_valid():
            report = form.save(commit=False)
            report.published_by = request.user
            report.save()

            log_audit_action(
                action_type=AuditLog.ActionType.REPORT_PUBLISH,
                module="REPORTS",
                description=(
                    f"User '{request.user.username}' published report '{report.title}' "
                    f"({report.report_category}, {'public' if report.is_public else 'private'})."
                ),
                user=request.user,
                record_id=report.id,
                record_repr=str(report),
                request=request,
            )
            messages.success(request, f"Report '{report.title}' has been published.")
            return redirect("reports:published_reports_manage")
    else:
        form = PublishedReportForm()

    return render(
        request,
        "reports/published_report_form.html",
        {"page_title": "Publish Report", "form": form},
    )


@analyst_required
def published_report_toggle_visibility_view(request, pk):
    """
    Switches a published report between public and private (unpublish / republish).
    """
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])

    report = get_object_or_404(PublishedReport, pk=pk)
    if not _can_manage_report(request.user, report):
        return render_access_denied(request, message="You can only manage reports you published.")

    report.is_public = not report.is_public
    report.save(update_fields=["is_public", "updated_at"])

    state = "public" if report.is_public else "private"
    log_audit_action(
        action_type=AuditLog.ActionType.REPORT_PUBLISH,
        module="REPORTS",
        description=f"User '{request.user.username}' set report '{report.title}' to {state}.",
        user=request.user,
        record_id=report.id,
        record_repr=str(report),
        request=request,
    )
    messages.success(request, f"Report '{report.title}' is now {state}.")
    return redirect("reports:published_reports_manage")


@analyst_required
def published_report_delete_view(request, pk):
    """
    Permanently removes a published report and its attached file.
    """
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])

    report = get_object_or_404(PublishedReport, pk=pk)
    if not _can_manage_report(request.user, report):
        return render_access_denied(request, message="You can only manage reports you published.")

    title, report_id, report_repr = report.title, report.id, str(report)
    if report.file:
        report.file.delete(save=False)
    report.delete()

    log_audit_action(
        action_type=AuditLog.ActionType.CONFIG_CHANGE,
        module="REPORTS",
        description=f"User '{request.user.username}' deleted published report '{title}'.",
        user=request.user,
        record_id=report_id,
        record_repr=report_repr,
        request=request,
    )
    messages.success(request, f"Report '{title}' was deleted.")
    return redirect("reports:published_reports_manage")


@analyst_required
def published_report_download_view(request, pk):
    """
    Staff download of a published report file, including private reports.
    """
    report = get_object_or_404(PublishedReport, pk=pk)
    if not _can_manage_report(request.user, report):
        return render_access_denied(request, message="You can only access reports you published.")
    if not report.file or not os.path.exists(report.file.path):
        return HttpResponseBadRequest("No document file attached to this report.")

    from django.http import FileResponse
    return FileResponse(open(report.file.path, "rb"), as_attachment=True, filename=os.path.basename(report.file.name))
