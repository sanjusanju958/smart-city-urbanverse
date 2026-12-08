"""
UrbanVerse - Core Models
Phase 4: Municipal Architecture Models (City, Department, AuditLog, Notification).
"""

from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError


class City(models.Model):
    """
    Municipal jurisdiction supporting multiple urban planning projects.
    """

    class DevelopmentStatus(models.TextChoices):
        PLANNING = "PLANNING", "Planning Phase"
        DEVELOPING = "DEVELOPING", "Developing"
        DEVELOPED = "DEVELOPED", "Developed"
        SMART_CITY = "SMART_CITY", "Smart City Designated"

    name = models.CharField(max_length=150, help_text="Municipal city name.")
    state = models.CharField(max_length=100, help_text="State or province.")
    country = models.CharField(max_length=100, default="India", help_text="Country name.")
    population = models.PositiveBigIntegerField(default=0, help_text="Estimated municipal population.")
    geographic_area = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text="Geographic surface area in square kilometers.",
    )
    description = models.TextField(blank=True, help_text="Overview of city geography, zoning, and administration.")
    development_status = models.CharField(
        max_length=30,
        choices=DevelopmentStatus.choices,
        default=DevelopmentStatus.DEVELOPING,
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Designates whether this city is active for municipal planning submissions.",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_cities",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="updated_cities",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "City"
        verbose_name_plural = "Cities"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["name", "state", "country"],
                name="unique_city_state_country",
            )
        ]
        indexes = [
            models.Index(fields=["name"]),
            models.Index(fields=["development_status"]),
            models.Index(fields=["is_active"]),
        ]

    def clean(self):
        super().clean()
        if self.geographic_area is not None and self.geographic_area <= 0:
            raise ValidationError({"geographic_area": "Geographic area must be a positive value greater than zero."})

    def __str__(self):
        return f"{self.name}, {self.state}"


class Department(models.Model):
    """
    Municipal agency or planning division responsible for executing city projects.
    """

    name = models.CharField(max_length=150, help_text="Official department name.")
    code = models.CharField(
        max_length=30,
        unique=True,
        help_text="Unique department identifier code (e.g., TRANS, URBAN_DEV, ENV).",
    )
    description = models.TextField(blank=True, help_text="Department responsibilities and oversight.")
    city = models.ForeignKey(
        City,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="departments",
        help_text="Associated municipal city jurisdiction (optional for state-wide agencies).",
    )
    head = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="headed_departments",
        help_text="Lead director or supervisor for this department.",
    )
    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name="departments",
        help_text="Personnel assigned to this department.",
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this department is currently operational.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Department"
        verbose_name_plural = "Departments"
        ordering = ["name"]
        indexes = [
            models.Index(fields=["code"]),
            models.Index(fields=["is_active"]),
        ]

    def clean(self):
        super().clean()
        if self.code:
            self.code = self.code.strip().upper()
            if not self.code.isalnum() and "_" not in self.code and "-" not in self.code:
                raise ValidationError({"code": "Department code may only contain alphanumeric characters, underscores, and hyphens."})

    def save(self, *args, **kwargs):
        if self.code:
            self.code = self.code.strip().upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.code})"


class AuditLog(models.Model):
    """
    Immutable audit trail recording critical administrative and system events.
    """

    class ActionType(models.TextChoices):
        LOGIN = "LOGIN", "User Login"
        LOGOUT = "LOGOUT", "User Logout"
        USER_CREATE = "USER_CREATE", "User Created"
        USER_UPDATE = "USER_UPDATE", "User Updated"
        USER_STATUS = "USER_STATUS", "User Status Changed"
        CITY_CREATE = "CITY_CREATE", "City Created"
        CITY_UPDATE = "CITY_UPDATE", "City Updated"
        CITY_STATUS = "CITY_STATUS", "City Status Changed"
        DEPT_CREATE = "DEPT_CREATE", "Department Created"
        DEPT_UPDATE = "DEPT_UPDATE", "Department Updated"
        DEPT_STATUS = "DEPT_STATUS", "Department Status Changed"
        DEPT_MEMBERS = "DEPT_MEMBERS", "Department Members Changed"
        PROJECT_CREATE = "PROJECT_CREATE", "Project Created"
        PROJECT_UPDATE = "PROJECT_UPDATE", "Project Updated"
        PROJECT_APPROVE = "PROJECT_APPROVE", "Project Approved"
        PROJECT_REJECT = "PROJECT_REJECT", "Project Rejected"
        PROJECT_CHANGES = "PROJECT_CHANGES", "Project Changes Requested"
        PROJECT_HOLD = "PROJECT_HOLD", "Project Placed on Hold"
        PROJECT_RESUME = "PROJECT_RESUME", "Project Resumed"
        PROJECT_STATUS = "PROJECT_STATUS", "Project Status Changed"
        INFRA_CREATE = "INFRA_CREATE", "Infrastructure Proposal Created"
        INFRA_UPDATE = "INFRA_UPDATE", "Infrastructure Proposal Updated"
        SUSTAIN_CREATE = "SUSTAIN_CREATE", "Sustainability Initiative Created"
        SUSTAIN_UPDATE = "SUSTAIN_UPDATE", "Sustainability Initiative Updated"
        DATASET_UPLOAD = "DATASET_UPLOAD", "Dataset Uploaded"
        DATASET_VALIDATE = "DATASET_VALIDATE", "Dataset Validated"
        DATASET_CLEAN = "DATASET_CLEAN", "Dataset Cleaned"
        ANALYTICS_RUN = "ANALYTICS_RUN", "Analytics Executed"
        REPORT_PUBLISH = "REPORT_PUBLISH", "Report Published"
        CONFIG_CHANGE = "CONFIG_CHANGE", "Configuration Changed"
        REPORT_EXPORT = "REPORT_EXPORT", "Report Exported"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    action_type = models.CharField(max_length=40, choices=ActionType.choices)
    module = models.CharField(max_length=50, help_text="Subsystem name (e.g. CITIES, PLANNING, ACCOUNTS).")
    record_id = models.CharField(max_length=100, blank=True, help_text="Identifier of affected object.")
    record_repr = models.CharField(max_length=255, blank=True, help_text="String representation of affected object.")
    description = models.TextField(help_text="Detailed audit event context.")
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Audit Log"
        verbose_name_plural = "Audit Logs"
        ordering = ["-timestamp"]
        indexes = [
            models.Index(fields=["action_type"]),
            models.Index(fields=["module"]),
            models.Index(fields=["timestamp"]),
        ]

    def __str__(self):
        actor = self.user.username if self.user else "System"
        return f"[{self.timestamp:%Y-%m-%d %H:%M}] {actor} - {self.action_type}: {self.description[:60]}"


class Notification(models.Model):
    """
    In-app notification system for municipal planners and administrators.
    """

    class NotificationType(models.TextChoices):
        INFO = "info", "Information"
        SUCCESS = "success", "Success"
        WARNING = "warning", "Warning"
        DANGER = "danger", "Action Required / Alert"

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="triggered_notifications",
    )
    title = models.CharField(max_length=200)
    message = models.TextField()
    notification_type = models.CharField(
        max_length=20,
        choices=NotificationType.choices,
        default=NotificationType.INFO,
    )
    link = models.CharField(max_length=255, blank=True, help_text="Optional target URL.")
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Notification"
        verbose_name_plural = "Notifications"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["recipient", "is_read"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        return f"To {self.recipient.username}: {self.title} ({'Read' if self.is_read else 'Unread'})"
