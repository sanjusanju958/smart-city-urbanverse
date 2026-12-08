"""
UrbanVerse - Analytics Models
Phase 6 & Phase 7: Urban Analytics Computations, Statistical Models, and Data Insights.
"""

from django.db import models
from django.conf import settings


class AnalyticsModelRun(models.Model):
    """
    Execution record of an urban analytics computation on an ingested civic dataset.
    Stores calculated statistical summaries, domain KPIs, and Chart.js telemetry.
    """

    class Domain(models.TextChoices):
        TRANSPORTATION = "TRANSPORTATION", "Transportation Analytics"
        POPULATION = "POPULATION", "Population Analytics"
        ENVIRONMENT = "ENVIRONMENT", "Environmental Analytics"
        WATER = "WATER", "Water Analytics"
        WASTE = "WASTE", "Waste Analytics"
        ENERGY = "ENERGY", "Energy Analytics"
        SUSTAINABILITY = "SUSTAINABILITY", "Sustainability Analytics"

    title = models.CharField(max_length=200, help_text="Analysis title or operational run name.")
    domain = models.CharField(max_length=40, choices=Domain.choices, default=Domain.TRANSPORTATION)
    dataset = models.ForeignKey(
        "datahub.Dataset",
        on_delete=models.CASCADE,
        related_name="analytics_runs",
        help_text="Source dataset used for analytical execution.",
    )
    city = models.ForeignKey(
        "core.City",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="analytics_runs",
        help_text="Target municipal jurisdiction.",
    )
    parameters = models.JSONField(
        default=dict,
        blank=True,
        help_text="Input variables, selected columns, date ranges, and model hyperparameters.",
    )
    results_summary = models.JSONField(
        default=dict,
        blank=True,
        help_text="Calculated mathematical metrics, domain KPIs, averages, percentiles, and counts.",
    )
    chart_data = models.JSONField(
        default=dict,
        blank=True,
        help_text="Pre-computed Chart.js chart payload (labels, datasets, scales).",
    )
    executed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="executed_analytics",
    )
    is_published = models.BooleanField(
        default=False,
        help_text="Approved for Public Viewer exploration.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Analytics Model Run"
        verbose_name_plural = "Analytics Model Runs"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["domain"]),
            models.Index(fields=["is_published"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        return f"{self.title} ({self.get_domain_display()})"


class DataInsight(models.Model):
    """
    Deterministic data-driven insight, statistical observation, or policy suggestion
    derived from urban analytics. Prepares structures for future Groq API integration (Phase 9).
    """

    class InsightType(models.TextChoices):
        STATISTICAL = "STATISTICAL", "Calculated Statistical Finding"
        ANOMALY = "ANOMALY", "Rule-Based Anomaly Observation"
        TREND = "TREND", "Temporal Trend Observation"
        POLICY_SUGGESTION = "POLICY_SUGGESTION", "Analytical Suggestion"

    dataset = models.ForeignKey(
        "datahub.Dataset",
        on_delete=models.CASCADE,
        related_name="insights",
    )
    analytics_run = models.ForeignKey(
        AnalyticsModelRun,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="insights",
    )
    insight_type = models.CharField(max_length=30, choices=InsightType.choices, default=InsightType.STATISTICAL)
    title = models.CharField(max_length=200)
    description = models.TextField(help_text="Narrative explanation of the finding or recommendation.")
    metric_reference = models.CharField(
        max_length=150,
        blank=True,
        help_text="Quantitative metric reference (e.g. 'PM2.5 exceeded threshold by 42%').",
    )
    is_published = models.BooleanField(
        default=False,
        help_text="Approved for Public Viewer AI Recommendations disclosure.",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="created_insights",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Data Insight"
        verbose_name_plural = "Data Insights"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["insight_type"]),
            models.Index(fields=["is_published"]),
        ]

    def __str__(self):
        return f"[{self.get_insight_type_display()}] {self.title}"
