"""
UrbanVerse - AI Engine Views
Phase 8: Centralized Generative AI Integration (Groq LLM Pipeline, Staging & Monitoring).
"""

import os
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Avg, Sum, Q
from django.http import JsonResponse
from django.conf import settings

from accounts.permissions import admin_required, planner_required, analyst_required, viewer_required
from core.models import City
from datahub.models import Dataset
from analytics.models import DataInsight
from .models import AIInteraction
from .services import (
    AIOrchestrator,
    is_groq_configured,
    get_current_api_key_info,
    verify_groq_api_key,
    update_env_file,
    RECOMMENDED_MODELS,
)


@admin_required
def admin_ai_monitoring_view(request):
    """
    Administrative AI Monitoring dashboard displaying token usage, latency metrics,
    Groq model status, request breakdown by module/role, and interaction logs.
    """
    search_query = request.GET.get("q", "").strip()
    status_filter = request.GET.get("status", "").strip()
    module_filter = request.GET.get("module", "").strip()
    role_filter = request.GET.get("role", "").strip()

    qs = AIInteraction.objects.select_related("user").order_by("-created_at")

    if search_query:
        qs = qs.filter(
            Q(module__icontains=search_query)
            | Q(model_name__icontains=search_query)
            | Q(prompt_preview__icontains=search_query)
            | Q(user__username__icontains=search_query)
            | Q(user_role__icontains=search_query)
        )

    if status_filter:
        qs = qs.filter(status=status_filter)

    if module_filter:
        qs = qs.filter(module=module_filter)

    if role_filter:
        qs = qs.filter(user_role=role_filter)

    # Telemetry Aggregates
    all_interactions = AIInteraction.objects.all()
    total_requests = all_interactions.count()
    success_count = all_interactions.filter(status__in=[AIInteraction.Status.SUCCESS, AIInteraction.Status.SIMULATED]).count()
    failed_count = all_interactions.filter(status=AIInteraction.Status.FAILED).count()

    success_rate = round((success_count / total_requests * 100), 1) if total_requests > 0 else 100.0
    failure_rate = round((failed_count / total_requests * 100), 1) if total_requests > 0 else 0.0

    stats = all_interactions.aggregate(
        total_tokens=Sum("total_tokens"),
        avg_latency=Avg("response_time_ms"),
    )
    total_tokens = stats["total_tokens"] or 0
    avg_latency = round(stats["avg_latency"] or 0, 1)

    # Breakdown by Role & Module
    requests_by_role = (
        all_interactions.values("user_role")
        .annotate(count=Count("id"))
        .order_by("-count")
    )
    requests_by_module = (
        all_interactions.values("module")
        .annotate(count=Count("id"))
        .order_by("-count")
    )
    recent_errors = all_interactions.filter(status=AIInteraction.Status.FAILED).order_by("-created_at")[:5]

    paginator = Paginator(qs, 15)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    is_key_configured = is_groq_configured()
    active_model = getattr(settings, "GROQ_MODEL", "llama-3.3-70b-versatile")

    # Groq Model Registry Configuration Status
    configured_models = [
        {
            "name": "llama-3.3-70b-versatile",
            "context_window": "128k tokens",
            "primary_use": "Urban Master Planning, Zoning Synthesis & Policy Evaluation",
            "staged_phase": "Phase 8 & 9 (Active)",
            "status": "Active Pipeline" if is_key_configured else "Awaiting API Key",
        },
        {
            "name": "llama-3.1-8b-instant",
            "context_window": "128k tokens",
            "primary_use": "Fast Telemetry Summaries, Real-time Validation Checks",
            "staged_phase": "Phase 8 & 9 (Active)",
            "status": "Active Pipeline" if is_key_configured else "Awaiting API Key",
        },
        {
            "name": "mixtral-8x7b-32768",
            "context_window": "32k tokens",
            "primary_use": "Multi-Modal Spatial Analysis & Demographic Projections",
            "staged_phase": "Phase 8 & 9 (Active)",
            "status": "Active Pipeline" if is_key_configured else "Awaiting API Key",
        },
    ]

    modules_list = (
        AIInteraction.objects.values_list("module", flat=True)
        .distinct()
        .order_by("module")
    )
    roles_list = (
        AIInteraction.objects.values_list("user_role", flat=True)
        .distinct()
        .exclude(user_role="")
        .order_by("user_role")
    )

    key_info = get_current_api_key_info()

    context = {
        "page_title": "AI Model Monitoring & Telemetry",
        "interactions": page_obj,
        "page_obj": page_obj,
        "total_requests": total_requests,
        "success_rate": success_rate,
        "failure_rate": failure_rate,
        "total_tokens": total_tokens,
        "avg_latency": avg_latency,
        "search_query": search_query,
        "status_filter": status_filter,
        "module_filter": module_filter,
        "role_filter": role_filter,
        "status_choices": AIInteraction.Status.choices,
        "configured_models": configured_models,
        "is_key_configured": is_key_configured,
        "active_model": active_model,
        "key_info": key_info,
        "recommended_models": RECOMMENDED_MODELS,
        "modules_list": modules_list,
        "roles_list": roles_list,
        "requests_by_role": requests_by_role,
        "requests_by_module": requests_by_module,
        "recent_errors": recent_errors,
    }
    return render(request, "ai_engine/admin_monitoring.html", context)


@admin_required
def admin_update_api_key_view(request):
    """
    Handles administrative updates to the Groq API key and default model.
    Updates .env, active settings, and records an AuditLog event.
    """
    if request.method != "POST":
        return redirect("ai_engine:admin_monitoring")

    new_key = request.POST.get("api_key", "").strip()
    new_model = request.POST.get("model", "").strip()
    verify_live = request.POST.get("verify_live") == "on"

    if not new_key:
        messages.error(request, "API Key cannot be empty.")
        return redirect("ai_engine:admin_monitoring")

    if verify_live:
        is_valid, msg, models = verify_groq_api_key(new_key)
        if not is_valid:
            messages.error(request, f"Validation failed: {msg}")
            return redirect("ai_engine:admin_monitoring")

    success, save_msg = update_env_file(new_key=new_key, new_model=new_model if new_model else None)
    if success:
        # Create audit trail log
        try:
            from core.models import AuditLog
            AuditLog.objects.create(
                user=request.user,
                action_type=AuditLog.ActionType.CONFIG_CHANGE,
                module="AI_ENGINE",
                record_repr="GROQ_API_KEY",
                description=f"Administrator updated Groq API key configuration (Target Model: {new_model or 'default'}).",
                ip_address=request.META.get("REMOTE_ADDR"),
            )
        except Exception:
            pass

        messages.success(request, "Groq API key configuration successfully updated and activated!")
    else:
        messages.error(request, f"Could not save key configuration: {save_msg}")

    return redirect("ai_engine:admin_monitoring")


@admin_required
def admin_test_api_key_view(request):
    """
    AJAX endpoint for testing API key connectivity against Groq Cloud.
    """
    if request.method != "POST":
        return JsonResponse({"success": False, "message": "POST required"}, status=405)

    test_key = request.POST.get("api_key", "").strip()
    if not test_key:
        # Use existing key
        info = get_current_api_key_info()
        test_key = info.get("raw_key", "")

    if not test_key:
        return JsonResponse({"success": False, "message": "No API key provided or currently configured to test."})

    is_valid, msg, models = verify_groq_api_key(test_key)
    return JsonResponse({
        "success": is_valid,
        "message": msg,
        "models_count": len(models),
    })


@planner_required
def planner_ai_assistant_view(request):
    """
    AI Planning Assistant Workbench (Phase 8).
    Connects to Groq generative AI to formulate structured 10-section development proposal drafts.
    Allows Planners to inspect, review, and transfer proposals to formal City Planning proposal drafts.
    """
    cities = City.objects.filter(is_active=True).order_by("name")

    capabilities = [
        {"id": "problem_analysis", "name": "Urban Problem Analysis", "icon": "bi-search", "desc": "Deconstruct civic deficits, congestion bottlenecks, and zoning anomalies."},
        {"id": "proposal_drafting", "name": "Development Proposal Drafting", "icon": "bi-file-earmark-text", "desc": "Structure comprehensive smart city project narratives and scopes."},
        {"id": "objective_suggestions", "name": "Planning Objective Suggestions", "icon": "bi-bullseye", "desc": "Formulate measurable, verifiable municipal KPIs and targets."},
        {"id": "strategy_recommendations", "name": "Strategy Recommendations", "icon": "bi-signpost-split", "desc": "Synthesize urban design, transit corridors, and zoning interventions."},
        {"id": "budget_timeline", "name": "Budget & Timeline Considerations", "icon": "bi-cash-coin", "desc": "Estimate capital expenditure milestones and phasing timelines."},
        {"id": "project_summary", "name": "Project Summary Generation", "icon": "bi-card-text", "desc": "Condense multi-page municipal proposals into executive summaries."},
        {"id": "infrastructure_rec", "name": "Infrastructure Recommendations", "icon": "bi-cone-striped", "desc": "Identify physical, digital, and utility infrastructure requirements."},
        {"id": "sustainability_strategies", "name": "Sustainable Development Strategies", "icon": "bi-tree", "desc": "Recommend ecological interventions, carbon reduction, and renewable adoption."},
        {"id": "risk_assessment", "name": "Risks & Constraints Analysis", "icon": "bi-shield-exclamation", "desc": "Identify regulatory, geological, environmental, and financial constraints."},
        {"id": "roadmap_generation", "name": "Implementation Roadmap", "icon": "bi-calendar-range", "desc": "Generate phased development roadmaps, milestones, and work packages."},
    ]

    generated_proposal = None
    warning_message = ""
    is_simulated = False
    form_data = {}

    if request.method == "POST":
        city_id = request.POST.get("city_id") or request.POST.get("city")
        category = request.POST.get("category", "TRANSPORTATION").strip()
        title = request.POST.get("title", "").strip()
        problem = request.POST.get("problem_statement") or request.POST.get("problem", "").strip()
        strategies = request.POST.get("proposed_strategies") or request.POST.get("strategies", "").strip()
        capability = request.POST.get("capability", "proposal_drafting").strip()

        city_obj = City.objects.filter(pk=city_id).first() if city_id else None
        city_name = city_obj.name if city_obj else "Universal Municipality"

        res = AIOrchestrator.orchestrate_planner_proposal(
            user=request.user,
            municipality=city_name,
            category=category,
            title=title or "Smart City Development Proposal",
            problem_statement=problem or "Civic infrastructure congestion and capacity deficits.",
            strategies=strategies,
            capability=capability,
        )

        generated_proposal = res.get("proposal")
        is_simulated = res.get("is_simulated", False)
        warning_message = res.get("warning", "")
        form_data = {
            "city_id": city_id,
            "category": category,
            "title": title,
            "problem": problem,
            "strategies": strategies,
            "capability": capability,
            "city_name": city_name,
        }

        # Support AJAX / JSON response
        if request.headers.get("x-requested-with") == "XMLHttpRequest" or request.content_type == "application/json":
            return JsonResponse({
                "success": res.get("success", True),
                "proposal": generated_proposal,
                "is_simulated": is_simulated,
                "warning": warning_message,
                "city_name": city_name,
            })

    context = {
        "page_title": "AI Planning Assistant Workbench",
        "cities": cities,
        "capabilities": capabilities,
        "generated_proposal": generated_proposal,
        "is_simulated": is_simulated,
        "warning_message": warning_message,
        "form_data": form_data,
        "is_groq_active": is_groq_configured(),
    }
    return render(request, "ai_engine/planner_assistant.html", context)


@analyst_required
def analyst_ai_insights_view(request):
    """
    Phase 8: AI Data Insights Console for Urban Analysts.
    Uses Groq generative AI to synthesize empirical statistical observations,
    anomaly diagnostics, and actionable policy suggestions from verified dataset summaries.
    """
    dataset_id = request.GET.get("dataset_id")
    insight_type = request.GET.get("type", "").strip()

    datasets = Dataset.objects.exclude(status=Dataset.Status.FAILED).order_by("title")
    selected_dataset = None

    if dataset_id:
        selected_dataset = get_object_or_404(Dataset, pk=dataset_id)
    elif datasets.exists():
        selected_dataset = datasets.first()

    if selected_dataset and request.method == "POST" and request.POST.get("action") == "generate":
        # Synthesize insights via centralized Groq orchestrator
        AIOrchestrator.orchestrate_analyst_insights(request.user, selected_dataset)
        messages.success(request, f"Generative AI data insights synthesized for '{selected_dataset.title}'.")
        return redirect(f"{request.path}?dataset_id={selected_dataset.pk}")

    insights_qs = DataInsight.objects.select_related("dataset", "created_by").order_by("-created_at")
    if selected_dataset:
        insights_qs = insights_qs.filter(dataset=selected_dataset)
    if insight_type:
        insights_qs = insights_qs.filter(insight_type=insight_type)

    paginator = Paginator(insights_qs, 9)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {
        "page_title": "AI Data Insights & Predictive Diagnostics",
        "datasets": datasets,
        "selected_dataset": selected_dataset,
        "insights": page_obj,
        "page_obj": page_obj,
        "insight_type": insight_type,
        "insight_types": DataInsight.InsightType.choices,
        "total_insights": insights_qs.count(),
        "is_groq_active": is_groq_configured(),
    }
    return render(request, "ai_engine/analyst_insights.html", context)


@viewer_required
def viewer_recommendations_view(request):
    """
    Phase 8: Public Viewer AI Recommendations Portal.
    Citizen transparency portal presenting authorized, published municipal insights
    and community policy briefs.
    Strictly excludes drafts, unpublished models, and internal system telemetry.
    """
    type_filter = request.GET.get("type", "").strip()

    qs = DataInsight.objects.filter(is_published=True).select_related("dataset").order_by("-created_at")
    if type_filter:
        qs = qs.filter(insight_type=type_filter)

    paginator = Paginator(qs, 9)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {
        "page_title": "Public AI Recommendations & Civic Insights",
        "recommendations": page_obj,
        "page_obj": page_obj,
        "type_filter": type_filter,
        "insight_types": DataInsight.InsightType.choices,
        "total_count": qs.count(),
    }
    return render(request, "ai_engine/viewer_recommendations.html", context)
