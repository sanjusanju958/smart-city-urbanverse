"""
UrbanVerse - Reports Models
Phase 4, Phase 6 & Phase 7: Administrative Reporting, Analyst Reports, and Public Viewer Published Reports.
"""

from django.db import models
from django.conf import settings


class ReportExportLog(models.Model):
    """
    Tracks administrative and analyst data exports and generated report downloads.
    """

    class ReportType(models.TextChoices):
        PROJECTS = "PROJECTS", "Projects Summary"
        CITIES = "CITIES", "Cities Overview"
        DEPARTMENTS = "DEPARTMENTS", "Departments Overview"
        USERS = "USERS", "User Roster & Activity"
        BUDGET = "BUDGET", "Municipal Budget Allocation"
        APPROVALS = "APPROVALS", "Approval Lifecycle Audit"
        DATASETS = "DATASETS", "Datasets Inventory"
        VALIDATION = "VALIDATION", "Data Validation Report"
        ANALYTICS = "ANALYTICS", "Urban Analytics Report"
        SUSTAINABILITY_ANALYTICS = "SUSTAINABILITY_ANALYTICS", "Sustainability Analytics Report"
        PUBLIC_SUMMARY = "PUBLIC_SUMMARY", "Public City Transparency Summary"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="exported_reports",
    )
    report_type = models.CharField(max_length=40, choices=ReportType.choices)
    format = models.CharField(max_length=10, default="CSV")
    filters_applied = models.JSONField(default=dict, blank=True)
    records_exported = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Report Export Log"
        verbose_name_plural = "Report Export Logs"
        ordering = ["-created_at"]

    def __str__(self):
        actor = self.user.username if self.user else "System"
        return f"{self.report_type} ({self.format}) - {self.records_exported} records by {actor}"


class PublishedReport(models.Model):
    """
    Formal published municipal report approved for Public Viewer disclosure.
    Read-only for Viewers.
    """

    class ReportCategory(models.TextChoices):
        CITY_DEVELOPMENT = "CITY_DEVELOPMENT", "City Development Report"
        PROJECT_SUMMARY = "PROJECT_SUMMARY", "Public Project Report"
        INFRASTRUCTURE = "INFRASTRUCTURE", "Infrastructure Overview Report"
        URBAN_ANALYTICS = "URBAN_ANALYTICS", "Urban Analytics Report"
        SUSTAINABILITY = "SUSTAINABILITY", "Sustainability & Climate Report"
        ENVIRONMENTAL = "ENVIRONMENTAL", "Environmental Quality Report"

    title = models.CharField(max_length=200, help_text="Public report title.")
    report_category = models.CharField(
        max_length=50,
        choices=ReportCategory.choices,
        default=ReportCategory.CITY_DEVELOPMENT,
    )
    city = models.ForeignKey(
        "core.City",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="published_reports",
    )
    summary = models.TextField(help_text="Executive summary of the report.")
    content_json = models.JSONField(
        default=dict,
        blank=True,
        help_text="Structured metrics and summary table data for web rendering.",
    )
    file = models.FileField(
        upload_to="reports/published/%Y/%m/",
        null=True,
        blank=True,
        help_text="Optional downloadable report document (CSV / PDF / XLSX).",
    )
    is_public = models.BooleanField(
        default=True,
        help_text="Designates whether this report is accessible by Public Viewers.",
    )
    published_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="published_reports",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Published Report"
        verbose_name_plural = "Published Reports"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["report_category"]),
            models.Index(fields=["is_public"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        return f"{self.title} ({self.get_report_category_display()})"
