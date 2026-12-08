"""
UrbanVerse - DataHub Views
Phase 6: Dataset Management, Upload, Processing, Validation, Cleaning, and Previews.
"""

import os
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpResponse, Http404, HttpResponseBadRequest, FileResponse
from django.utils import timezone

from accounts.permissions import analyst_required
from core.models import City, AuditLog
from core.services import log_audit_action
from .models import Dataset, DatasetVersion, DataValidationReport
from .forms import DatasetUploadForm, DatasetMetadataForm, DataCleaningForm
from .services import (
    process_dataset_ingestion,
    run_data_validation,
    clean_dataset_and_create_version,
    load_dataset_dataframe,
    generate_safe_filename,
)


@analyst_required
def dataset_list_view(request):
    """
    Dataset Catalog: Search, filter by category, city, status, and pagination.
    """
    search_query = request.GET.get("q", "").strip()
    category_filter = request.GET.get("category", "").strip()
    city_filter = request.GET.get("city", "").strip()
    status_filter = request.GET.get("status", "").strip()

    qs = Dataset.objects.select_related("city", "uploaded_by").order_by("-created_at")

    if search_query:
        qs = qs.filter(
            Q(title__icontains=search_query)
            | Q(description__icontains=search_query)
            | Q(data_source__icontains=search_query)
            | Q(original_filename__icontains=search_query)
        )

    if category_filter:
        qs = qs.filter(category=category_filter)
    if city_filter:
        qs = qs.filter(city_id=city_filter)
    if status_filter:
        qs = qs.filter(status=status_filter)

    paginator = Paginator(qs, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    cities = City.objects.filter(is_active=True).order_by("name")

    context = {
        "page_title": "Dataset Management",
        "datasets": page_obj,
        "page_obj": page_obj,
        "search_query": search_query,
        "category_filter": category_filter,
        "city_filter": city_filter,
        "status_filter": status_filter,
        "cities": cities,
        "category_choices": Dataset.Category.choices,
        "status_choices": Dataset.Status.choices,
        "total_count": qs.count(),
    }
    return render(request, "datahub/dataset_list.html", context)


@analyst_required
def dataset_upload_view(request):
    """
    Uploads and registers a new civic dataset file.
    Validates file extension, size, and magic bytes, then processes schema.
    """
    if request.method == "POST":
        form = DatasetUploadForm(request.POST, request.FILES)
        if form.is_valid():
            dataset = form.save(commit=False)
            dataset.uploaded_by = request.user

            uploaded_file = request.FILES["file"]
            dataset.original_filename = uploaded_file.name
            dataset.file_size = uploaded_file.size
            dataset.file_type = Dataset.FileType.XLSX if uploaded_file.name.lower().endswith(".xlsx") else Dataset.FileType.CSV

            # Rename file safely to prevent path traversal & collisions
            safe_name = generate_safe_filename(uploaded_file.name)
            uploaded_file.name = safe_name
            dataset.save()

            # Process ingestion (count rows, cols, extract schema)
            result = process_dataset_ingestion(dataset)

            log_audit_action(
                action_type=AuditLog.ActionType.DATASET_UPLOAD,
                module="DATAHUB",
                description=f"Analyst '{request.user.username}' uploaded dataset '{dataset.title}' ({dataset.file_type}, {dataset.row_count} rows).",
                user=request.user,
                record_id=dataset.id,
                record_repr=str(dataset),
                request=request,
            )

            if result["success"]:
                messages.success(request, f"Dataset '{dataset.title}' uploaded and processed successfully ({dataset.row_count} records).")
            else:
                messages.warning(request, f"Dataset uploaded, but initial ingestion encountered an issue: {result.get('error')}")

            return redirect("datahub:dataset_detail", pk=dataset.pk)
    else:
        form = DatasetUploadForm()

    context = {
        "page_title": "Upload Municipal Dataset",
        "form": form,
    }
    return render(request, "datahub/dataset_upload.html", context)


@analyst_required
def dataset_detail_view(request, pk):
    """
    Displays dataset metadata, schema profile, and a safe limited preview (first 50 rows).
    """
    dataset = get_object_or_404(
        Dataset.objects.select_related("city", "uploaded_by").prefetch_related("versions", "validation_reports"),
        pk=pk,
    )

    preview_headers = []
    preview_rows = []
    preview_error = ""

    try:
        active_file = dataset.active_file
        df_preview = load_dataset_dataframe(active_file, dataset.file_type, nrows=50)
        preview_headers = df_preview.columns.tolist()
        preview_rows = df_preview.fillna("—").values.tolist()
    except Exception as e:
        preview_error = f"Unable to generate file preview: {str(e)}"

    latest_validation = dataset.validation_reports.order_by("-created_at").first()
    versions = dataset.versions.order_by("-version_number")

    context = {
        "page_title": f"Dataset: {dataset.title}",
        "dataset": dataset,
        "preview_headers": preview_headers,
        "preview_rows": preview_rows,
        "preview_error": preview_error,
        "latest_validation": latest_validation,
        "versions": versions,
    }
    return render(request, "datahub/dataset_detail.html", context)


@analyst_required
def dataset_download_view(request, pk):
    """
    Secure file streaming for authorized analysts.
    """
    dataset = get_object_or_404(Dataset, pk=pk)
    target_file = dataset.active_file

    if not target_file or not os.path.exists(target_file.path):
        raise Http404("Dataset file not found on disk.")

    response = FileResponse(open(target_file.path, "rb"), as_attachment=True, filename=dataset.original_filename)
    return response


@analyst_required
def dataset_edit_view(request, pk):
    """
    Edits a dataset's descriptive metadata (title, category, city, source,
    description, visibility). The data file itself is not replaced here.
    """
    dataset = get_object_or_404(Dataset, pk=pk)

    if request.method == "POST":
        form = DatasetMetadataForm(request.POST, instance=dataset)
        if form.is_valid():
            dataset = form.save()
            log_audit_action(
                action_type=AuditLog.ActionType.CONFIG_CHANGE,
                module="DATAHUB",
                description=f"Analyst '{request.user.username}' edited metadata of dataset '{dataset.title}'.",
                user=request.user,
                record_id=dataset.id,
                record_repr=str(dataset),
                request=request,
            )
            messages.success(request, f"Dataset '{dataset.title}' updated.")
            return redirect("datahub:dataset_detail", pk=dataset.pk)
    else:
        form = DatasetMetadataForm(instance=dataset)

    return render(request, "datahub/dataset_edit.html", {
        "page_title": f"Edit Dataset: {dataset.title}",
        "form": form,
        "dataset": dataset,
    })


@analyst_required
def dataset_version_download_view(request, pk, version_pk):
    """
    Secure, role-checked download of a cleaned/derived dataset version.
    Replaces direct /media/ links, which bypass authorization and are not
    served at all when DEBUG is off.
    """
    version = get_object_or_404(DatasetVersion, pk=version_pk, dataset_id=pk)
    if not version.file or not os.path.exists(version.file.path):
        raise Http404("Dataset version file not found on disk.")

    filename = os.path.basename(version.file.name)
    return FileResponse(open(version.file.path, "rb"), as_attachment=True, filename=filename)


@analyst_required
def dataset_delete_view(request, pk):
    """
    Deletes dataset and its media files.
    """
    dataset = get_object_or_404(Dataset, pk=pk)

    if request.method == "POST":
        title = dataset.title
        dataset.delete()
        messages.success(request, f"Dataset '{title}' deleted.")
        return redirect("datahub:dataset_list")

    context = {
        "page_title": f"Delete Dataset: {dataset.title}",
        "dataset": dataset,
    }
    return render(request, "datahub/dataset_confirm_delete.html", context)


# ------------------------------------------------------------------------------
# Data Validation Views
# ------------------------------------------------------------------------------

@analyst_required
def validation_list_view(request):
    """
    Catalogs all automated data validation reports.
    """
    reports = DataValidationReport.objects.select_related("dataset", "validated_by").order_by("-created_at")

    paginator = Paginator(reports, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    datasets = Dataset.objects.exclude(status=Dataset.Status.FAILED).order_by("title")

    context = {
        "page_title": "Data Validation & Quality Assurance",
        "reports": page_obj,
        "page_obj": page_obj,
        "datasets": datasets,
        "total_count": reports.count(),
    }
    return render(request, "datahub/validation_list.html", context)


@analyst_required
def validation_run_view(request, pk):
    """
    Executes automated data quality validation on the specified dataset.
    """
    dataset = get_object_or_404(Dataset, pk=pk)

    if request.method == "POST":
        report = run_data_validation(dataset, request.user)

        log_audit_action(
            action_type=AuditLog.ActionType.DATASET_VALIDATE,
            module="DATAHUB",
            description=f"Analyst '{request.user.username}' validated dataset '{dataset.title}' (Quality Score: {report.quality_score}%).",
            user=request.user,
            record_id=dataset.id,
            record_repr=str(dataset),
            request=request,
        )

        messages.success(request, f"Validation completed for '{dataset.title}'. Quality Score: {report.quality_score}%.")
        return redirect("datahub:validation_detail", pk=report.pk)

    return redirect("datahub:dataset_detail", pk=dataset.pk)


@analyst_required
def validation_detail_view(request, pk):
    """
    Displays comprehensive quality breakdown, missing value tallies, and row issues.
    """
    report = get_object_or_404(
        DataValidationReport.objects.select_related("dataset", "validated_by", "version"),
        pk=pk,
    )

    context = {
        "page_title": f"Validation Report: {report.dataset.title}",
        "report": report,
        "dataset": report.dataset,
    }
    return render(request, "datahub/validation_detail.html", context)


# ------------------------------------------------------------------------------
# Data Cleaning Views
# ------------------------------------------------------------------------------

@analyst_required
def dataset_clean_view(request, pk):
    """
    Non-destructive data cleaning workbench:
    Creates a new DatasetVersion without modifying or overwriting the original file.
    """
    dataset = get_object_or_404(Dataset, pk=pk)

    if request.method == "POST":
        form = DataCleaningForm(request.POST)
        if form.is_valid():
            drop_dups = form.cleaned_data["drop_duplicates"]
            strategy = form.cleaned_data["missing_strategy"]
            fill_method = form.cleaned_data["fill_method"]

            version = clean_dataset_and_create_version(
                dataset=dataset,
                user=request.user,
                drop_duplicates=drop_dups,
                missing_strategy=strategy,
                fill_method=fill_method,
            )

            log_audit_action(
                action_type=AuditLog.ActionType.DATASET_CLEAN,
                module="DATAHUB",
                description=f"Analyst '{request.user.username}' cleaned dataset '{dataset.title}' creating v{version.version_number}.",
                user=request.user,
                record_id=dataset.id,
                record_repr=str(dataset),
                request=request,
            )

            messages.success(
                request,
                f"Data cleaning executed successfully. Created clean version v{version.version_number} ({version.row_count} rows). Original file preserved."
            )
            return redirect("datahub:dataset_detail", pk=dataset.pk)
    else:
        form = DataCleaningForm()

    context = {
        "page_title": f"Clean Dataset: {dataset.title}",
        "dataset": dataset,
        "form": form,
    }
    return render(request, "datahub/dataset_clean.html", context)


@analyst_required
def seed_analyst_data_view(request):
    """
    Seeds comprehensive municipal mock datasets, validation reports, and analytics models.
    Can be triggered via POST directly from the Analyst UI.
    """
    if request.method == "POST":
        from .seed import seed_analyst_mock_data
        result = seed_analyst_mock_data(user=request.user, clear_existing=False)
        messages.success(
            request,
            f"Successfully seeded {result['datasets_count']} civic datasets, "
            f"{result['validations_count']} quality validations, and "
            f"{result['analytics_count']} analytics runs."
        )
        referer = request.META.get("HTTP_REFERER")
        if referer and ("/dashboard/analyst/" in referer or "/datahub/" in referer):
            return redirect(referer)
        return redirect("accounts:analyst_dashboard")

    return redirect("datahub:dataset_list")
