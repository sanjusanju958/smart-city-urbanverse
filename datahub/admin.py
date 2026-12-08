from django.contrib import admin
from .models import Dataset, DatasetVersion, DataValidationReport


@admin.register(Dataset)
class DatasetAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "city", "file_type", "status", "row_count", "column_count", "is_public", "uploaded_by", "created_at")
    list_filter = ("category", "status", "file_type", "is_public", "city")
    search_fields = ("title", "description", "data_source", "original_filename")
    readonly_fields = ("file_size", "row_count", "column_count", "columns_schema", "created_at", "updated_at")


@admin.register(DatasetVersion)
class DatasetVersionAdmin(admin.ModelAdmin):
    list_display = ("dataset", "version_number", "version_type", "row_count", "column_count", "created_by", "created_at")
    list_filter = ("version_type",)
    search_fields = ("dataset__title",)


@admin.register(DataValidationReport)
class DataValidationReportAdmin(admin.ModelAdmin):
    list_display = ("dataset", "quality_score", "total_records", "valid_records", "invalid_records", "missing_values_count", "duplicate_rows_count", "validated_by", "created_at")
    list_filter = ("quality_score",)
    search_fields = ("dataset__title",)
