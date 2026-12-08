from django.contrib import admin
from .models import AnalyticsModelRun, DataInsight


@admin.register(AnalyticsModelRun)
class AnalyticsModelRunAdmin(admin.ModelAdmin):
    list_display = ("title", "domain", "dataset", "city", "is_published", "executed_by", "created_at")
    list_filter = ("domain", "is_published", "city")
    search_fields = ("title", "dataset__title")


@admin.register(DataInsight)
class DataInsightAdmin(admin.ModelAdmin):
    list_display = ("title", "insight_type", "dataset", "is_published", "created_by", "created_at")
    list_filter = ("insight_type", "is_published")
    search_fields = ("title", "description", "metric_reference")
