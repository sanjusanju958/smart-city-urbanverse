from django.contrib import admin
from .models import ReportExportLog, PublishedReport


@admin.register(ReportExportLog)
class ReportExportLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "report_type", "format", "records_exported", "user")
    list_filter = ("report_type", "format")
    search_fields = ("user__username",)
    readonly_fields = [f.name for f in ReportExportLog._meta.fields]


@admin.register(PublishedReport)
class PublishedReportAdmin(admin.ModelAdmin):
    list_display = ("title", "report_category", "city", "is_public", "published_by", "created_at")
    list_filter = ("report_category", "is_public", "city")
    search_fields = ("title", "summary")
