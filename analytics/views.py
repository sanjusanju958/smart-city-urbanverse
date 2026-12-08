"""
UrbanVerse - Analytics Views
Phase 6 & 7: Urban Analytics, Interactive Visualization Hub, Sustainability Analytics,
and Public Viewer Analytics Portal.
"""

import json
import pandas as pd
import numpy as np
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse, HttpResponseBadRequest, HttpResponseNotAllowed
from django.utils.http import url_has_allowed_host_and_scheme
from django.urls import reverse

from accounts.permissions import analyst_required, viewer_required
from core.models import City, AuditLog
from core.services import log_audit_action
from datahub.models import Dataset
from .models import AnalyticsModelRun, DataInsight
from .services import UrbanAnalyticsEngine, AIDataInsightsEngine
from .forms import AnalyticsRunForm


@analyst_required
def urban_analytics_view(request):
    """
    Multi-domain computational analytics console.
    Executes domain algorithms across Transportation, Population, Environment,
    Water, Waste, Energy, and Sustainability datasets.
    """
    domain = request.GET.get("domain", AnalyticsModelRun.Domain.TRANSPORTATION).strip()
    dataset_id = request.GET.get("dataset_id")
    city_id = request.GET.get("city_id")

    datasets = Dataset.objects.exclude(status=Dataset.Status.FAILED).order_by("title")
    cities = City.objects.filter(is_active=True).order_by("name")

    selected_dataset = None
    analytics_result = None
    error_message = None

    if dataset_id:
        selected_dataset = get_object_or_404(Dataset, pk=dataset_id)
    elif datasets.exists():
        # Match domain to category if possible, otherwise use first
        matching = datasets.filter(category=domain).first()
        selected_dataset = matching if matching else datasets.first()

    if selected_dataset:
        try:
            city_obj = City.objects.filter(pk=city_id).first() if city_id else selected_dataset.city
            analytics_result = UrbanAnalyticsEngine.execute_domain_analysis(
                domain=domain,
                dataset=selected_dataset,
                city=city_obj,
            )

            # Option to save execution
            if request.method == "POST" and request.POST.get("action") == "save_run":
                title = request.POST.get("run_title", f"{selected_dataset.title} - {domain.title()} Run").strip()
                is_pub = request.POST.get("is_published") == "on"

                run = AnalyticsModelRun.objects.create(
                    title=title,
                    domain=domain,
                    dataset=selected_dataset,
                    city=city_obj,
                    parameters={"domain": domain, "dataset_id": selected_dataset.id},
                    results_summary=analytics_result.get("metrics", {}),
                    chart_data=analytics_result.get("chart_data", {}),
                    executed_by=request.user,
                    is_published=is_pub,
                )

                # Generate matching data insights
                AIDataInsightsEngine.generate_insights_for_dataset(selected_dataset, request.user)

                log_audit_action(
                    action_type=AuditLog.ActionType.ANALYTICS_RUN,
                    module="ANALYTICS",
                    description=f"Analyst '{request.user.username}' executed {domain} analytics on '{selected_dataset.title}'.",
                    user=request.user,
                    record_id=run.id,
                    record_repr=str(run),
                    request=request,
                )

                messages.success(request, f"Analytics run '{run.title}' recorded and insights synthesized.")
                return redirect("analytics:urban_analytics")

        except Exception as e:
            error_message = str(e)

    recent_runs = AnalyticsModelRun.objects.select_related("dataset", "city").order_by("-created_at")[:6]

    context = {
        "page_title": "Urban Analytics & Forecasting",
        "domain": domain,
        "domains": AnalyticsModelRun.Domain.choices,
        "datasets": datasets,
        "cities": cities,
        "selected_dataset": selected_dataset,
        "city_id": city_id,
        "analytics_result": analytics_result,
        "error_message": error_message,
        "recent_runs": recent_runs,
        "chart_json": json.dumps(analytics_result.get("chart_data", {})) if analytics_result else "{}",
    }
    return render(request, "analytics/urban_analytics.html", context)


@analyst_required
def visualization_view(request):
    """
    Interactive visualization hub:
    Configure Chart.js visualizations (bar, line, doughnut, pie) across chosen dataset columns.
    """
    dataset_id = request.GET.get("dataset_id")
    x_col = request.GET.get("x_col", "")
    y_col = request.GET.get("y_col", "")
    chart_type = request.GET.get("chart_type", "bar")

    datasets = Dataset.objects.exclude(status=Dataset.Status.FAILED).order_by("title")
    selected_dataset = None
    columns = []
    chart_data = None
    error_message = None

    if dataset_id:
        selected_dataset = get_object_or_404(Dataset, pk=dataset_id)
    elif datasets.exists():
        selected_dataset = datasets.first()

    if selected_dataset:
        try:
            df = UrbanAnalyticsEngine.get_dataframe(selected_dataset)
            columns = df.columns.tolist()

            if not x_col and len(columns) > 0:
                x_col = columns[0]
            if not y_col:
                numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
                y_col = numeric_cols[0] if numeric_cols else (columns[1] if len(columns) > 1 else columns[0])

            if x_col in df.columns and y_col in df.columns:
                # Convert y_col to numeric safely and remove NaNs
                df_clean = df.copy()
                df_clean[y_col] = pd.to_numeric(df_clean[y_col], errors="coerce")
                df_clean = df_clean.dropna(subset=[x_col, y_col])

                # Group by x_col if it contains categorical groupings (e.g., corridors, stations, wards)
                if df_clean[x_col].nunique() < len(df_clean) and df_clean[x_col].nunique() <= 30:
                    df_sub = df_clean.groupby(x_col, as_index=False)[y_col].mean().head(20)
                else:
                    df_sub = df_clean[[x_col, y_col]].head(25)

                labels = [str(v)[:30] for v in df_sub[x_col].tolist()]
                values = [round(float(v), 2) for v in df_sub[y_col].tolist()]

                palette = [
                    "#3B82F6", "#10B981", "#F59E0B", "#06B6D4", "#EC4899",
                    "#8B5CF6", "#6366F1", "#14B8A6", "#F97316", "#84CC16",
                    "#E11D48", "#0284C7", "#D97706", "#7C3AED", "#059669",
                    "#4F46E5", "#2563EB", "#DB2777", "#65A30D", "#EA580C"
                ]

                if chart_type == "line":
                    dataset_config = {
                        "label": str(y_col),
                        "data": values,
                        "backgroundColor": "rgba(59, 130, 246, 0.16)",
                        "borderColor": "#2563EB",
                        "borderWidth": 2.5,
                        "fill": True,
                        "tension": 0.35,
                        "pointBackgroundColor": "#2563EB",
                        "pointBorderColor": "#FFFFFF",
                        "pointBorderWidth": 1.5,
                        "pointRadius": 4,
                    }
                elif chart_type in ["pie", "doughnut"]:
                    slice_colors = [palette[i % len(palette)] for i in range(len(labels))]
                    dataset_config = {
                        "label": str(y_col),
                        "data": values,
                        "backgroundColor": slice_colors,
                        "borderColor": "#FFFFFF",
                        "borderWidth": 2,
                    }
                else:  # bar
                    bar_colors = [palette[i % len(palette)] for i in range(len(labels))]
                    dataset_config = {
                        "label": str(y_col),
                        "data": values,
                        "backgroundColor": bar_colors,
                        "borderColor": bar_colors,
                        "borderWidth": 1,
                        "borderRadius": 4,
                    }

                chart_data = {
                    "type": chart_type,
                    "title": f"{y_col} across {x_col}",
                    "labels": labels,
                    "datasets": [dataset_config],
                }
        except Exception as e:
            error_message = f"Visualization error: {str(e)}"

    context = {
        "page_title": "Interactive Data Visualizations",
        "datasets": datasets,
        "selected_dataset": selected_dataset,
        "columns": columns,
        "x_col": x_col,
        "y_col": y_col,
        "chart_type": chart_type,
        "chart_data": chart_data,
        "chart_json": json.dumps(chart_data) if chart_data else "{}",
        "error_message": error_message,
    }
    return render(request, "analytics/visualization.html", context)


@analyst_required
def sustainability_analytics_view(request):
    """
    Dedicated Sustainability Analytics module:
    Evaluates empirical measurements, greenhouse emissions, renewable adoption,
    and compares against municipal policy targets.
    """
    city_filter = request.GET.get("city", "").strip()
    sustain_datasets = Dataset.objects.filter(
        Q(category=Dataset.Category.ENVIRONMENT)
        | Q(category=Dataset.Category.ENERGY)
        | Q(category=Dataset.Category.WATER)
        | Q(category=Dataset.Category.WASTE)
    ).exclude(status=Dataset.Status.FAILED).order_by("-created_at")

    selected_dataset = sustain_datasets.first()
    analytics_result = None

    if selected_dataset:
        try:
            analytics_result = UrbanAnalyticsEngine.run_sustainability_analytics(selected_dataset)
        except Exception:
            pass

    cities = City.objects.filter(is_active=True).order_by("name")

    context = {
        "page_title": "Sustainability Analytics & Climate Benchmarking",
        "datasets": sustain_datasets,
        "selected_dataset": selected_dataset,
        "analytics_result": analytics_result,
        "chart_json": json.dumps(analytics_result.get("chart_data", {})) if analytics_result else "{}",
        "cities": cities,
        "city_filter": city_filter,
    }
    return render(request, "analytics/sustainability_analytics.html", context)


# ------------------------------------------------------------------------------
# Phase 7: Public Viewer Analytics Views
# ------------------------------------------------------------------------------

@viewer_required
def viewer_analytics_view(request):
    """
    Public Viewer Read-Only Analytics Portal:
    Displays approved and published urban analytics runs and indicators.
    Strictly excludes raw datasets and unpublished internal analytics.
    """
    domain_filter = request.GET.get("domain", "").strip()
    city_filter = request.GET.get("city", "").strip()

    qs = AnalyticsModelRun.objects.filter(is_published=True).select_related("city", "dataset").order_by("-created_at")

    if domain_filter:
        qs = qs.filter(domain=domain_filter)
    if city_filter:
        qs = qs.filter(city_id=city_filter)

    paginator = Paginator(qs, 8)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    cities = City.objects.filter(is_active=True).order_by("name")

    context = {
        "page_title": "Public Urban Analytics & Indicators",
        "analytics_runs": page_obj,
        "page_obj": page_obj,
        "cities": cities,
        "domain_filter": domain_filter,
        "city_filter": city_filter,
        "domains": AnalyticsModelRun.Domain.choices,
        "total_published": qs.count(),
    }
    return render(request, "analytics/viewer_analytics.html", context)


# ------------------------------------------------------------------------------
# Publication controls: choose what citizens can see on the public portals
# ------------------------------------------------------------------------------

def _safe_next(request, default_name):
    """Redirect target taken from the POSTed `next`, restricted to this host."""
    target = request.POST.get("next", "")
    if target and url_has_allowed_host_and_scheme(
        target, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return target
    return reverse(default_name)


@analyst_required
def toggle_run_publish_view(request, pk):
    """
    Publishes or withdraws an analytics run on the public viewer analytics portal.
    """
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])

    run = get_object_or_404(AnalyticsModelRun, pk=pk)
    run.is_published = not run.is_published
    run.save(update_fields=["is_published"])

    state = "published to the public portal" if run.is_published else "withdrawn from the public portal"
    log_audit_action(
        action_type=AuditLog.ActionType.ANALYTICS_RUN,
        module="ANALYTICS",
        description=f"Analyst '{request.user.username}' {state}: analytics run '{run.title}'.",
        user=request.user,
        record_id=run.id,
        record_repr=str(run),
        request=request,
    )
    messages.success(request, f"Analytics run '{run.title}' {state}.")
    return redirect(_safe_next(request, "analytics:urban_analytics"))


@analyst_required
def toggle_insight_publish_view(request, pk):
    """
    Publishes or withdraws an AI data insight on the public recommendations page.
    """
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])

    insight = get_object_or_404(DataInsight, pk=pk)
    insight.is_published = not insight.is_published
    insight.save(update_fields=["is_published"])

    state = "published to the public portal" if insight.is_published else "withdrawn from the public portal"
    log_audit_action(
        action_type=AuditLog.ActionType.ANALYTICS_RUN,
        module="ANALYTICS",
        description=f"Analyst '{request.user.username}' {state}: data insight '{insight.title}'.",
        user=request.user,
        record_id=insight.id,
        record_repr=str(insight),
        request=request,
    )
    messages.success(request, f"Insight '{insight.title}' {state}.")
    return redirect(_safe_next(request, "ai_engine:analyst_ai_insights"))

