"""
UrbanVerse - AI Engine Models
Phase 4: AI Telemetry & Monitoring Infrastructure.
Note: Full Groq LLM execution is scheduled for Phase 9, but telemetry and monitoring
foundation models are active now.
"""

from django.db import models
from django.conf import settings


class AIInteraction(models.Model):
    """
    Audit and telemetry record for AI requests, token consumption, response latency, and health.
    """

    class Status(models.TextChoices):
        SUCCESS = "SUCCESS", "Success"
        FAILED = "FAILED", "Failed"
        SIMULATED = "SIMULATED", "Telemetry Staged"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ai_interactions",
    )
    user_role = models.CharField(max_length=30, blank=True, help_text="Role of requesting user.")
    module = models.CharField(
        max_length=80,
        help_text="Functional module calling AI (e.g., AI Planning Assistant, Urban Analytics).",
    )
    request_category = models.CharField(max_length=80, blank=True, help_text="Specific domain or capability.")
    provider = models.CharField(max_length=50, default="Groq")
    model_name = models.CharField(max_length=100, default="llama-3.3-70b-versatile")
    prompt_preview = models.CharField(max_length=255, blank=True)
    response_preview = models.TextField(blank=True)
    tokens_prompt = models.PositiveIntegerField(default=0)
    tokens_completion = models.PositiveIntegerField(default=0)
    total_tokens = models.PositiveIntegerField(default=0)
    response_time_ms = models.PositiveIntegerField(default=0, help_text="Latency in milliseconds.")
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.SIMULATED,
    )
    error_category = models.CharField(max_length=80, blank=True, help_text="Categorized error identifier.")
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "AI Interaction"
        verbose_name_plural = "AI Interactions"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["module"]),
            models.Index(fields=["model_name"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        user_str = self.user.username if self.user else "Anonymous"
        return f"[{self.status}] {self.module} ({self.model_name}) - {self.total_tokens} tokens by {user_str}"
