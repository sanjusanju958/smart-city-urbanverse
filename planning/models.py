"""
UrbanVerse - Planning Models
Phase 4 & Phase 5: Municipal Projects, Lifecycle Workflow, Milestones,
Infrastructure Proposals, and Sustainability Initiatives.
"""

import uuid
from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone


class Project(models.Model):
    """
    Municipal smart city planning initiative with approval lifecycle and departmental association.
    """

    class Category(models.TextChoices):
        INFRASTRUCTURE = "INFRASTRUCTURE", "Urban Infrastructure"
        TRANSPORTATION = "TRANSPORTATION", "Smart Transportation"
        SUSTAINABILITY = "SUSTAINABILITY", "Environmental & Sustainability"
        SMART_GOVERNANCE = "SMART_GOVERNANCE", "Smart Governance & IoT"
        HOUSING = "HOUSING", "Affordable Housing & Zoning"
        ENERGY = "ENERGY", "Clean Energy & Utilities"
        WATER_SANITATION = "WATER_SANITATION", "Water & Sanitation"
        PUBLIC_SAFETY = "PUBLIC_SAFETY", "Public Safety & Disaster Management"
        OTHER = "OTHER", "Other Urban Initiative"

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        PENDING_REVIEW = "PENDING_REVIEW", "Pending Approval"
        APPROVED = "APPROVED", "Approved"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        COMPLETED = "COMPLETED", "Completed"
        REJECTED = "REJECTED", "Rejected"
        ON_HOLD = "ON_HOLD", "On Hold"

    class Priority(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"
        CRITICAL = "CRITICAL", "Critical"

    title = models.CharField(max_length=200, help_text="Project title.")
    code = models.CharField(
        max_length=40,
        unique=True,
        blank=True,
        help_text="Unique project identifier code (e.g. PRJ-2026-DEL-001).",
    )
    description = models.TextField(help_text="Comprehensive project description and scope.")
    problem_statement = models.TextField(
        blank=True,
        help_text="Core urban planning challenge, deficit, or problem statement.",
    )
    proposed_strategies = models.TextField(
        blank=True,
        help_text="Proposed urban interventions, zoning adjustments, and execution methodology.",
    )
    city = models.ForeignKey(
        "core.City",
        on_delete=models.PROTECT,
        related_name="projects",
        help_text="Jurisdiction city where this project is planned.",
    )
    department = models.ForeignKey(
        "core.Department",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="projects",
        help_text="Executing municipal department.",
    )
    category = models.CharField(
        max_length=30,
        choices=Category.choices,
        default=Category.INFRASTRUCTURE,
    )
    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    priority = models.CharField(
        max_length=20,
        choices=Priority.choices,
        default=Priority.MEDIUM,
    )
    budget = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0.00,
        help_text="Allocated municipal budget in standard currency units.",
    )
    progress_percentage = models.PositiveSmallIntegerField(
        default=0,
        help_text="Execution progress (0-100%).",
    )
    start_date = models.DateField(null=True, blank=True, help_text="Planned project kick-off date.")
    end_date = models.DateField(null=True, blank=True, help_text="Target project completion date.")
    objectives = models.TextField(blank=True, help_text="Key measurable deliverables and goals.")
    target_benefits = models.TextField(blank=True, help_text="Projected citizen and municipal benefits.")
    location = models.CharField(max_length=255, blank=True, help_text="Specific zone, ward, or geographic coordinate area.")

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_projects",
    )
    lead_planner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="managed_projects",
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_projects",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    admin_feedback = models.TextField(
        blank=True,
        help_text="Administrative remarks or mandatory reason for rejection/revision.",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Project"
        verbose_name_plural = "Projects"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["code"]),
            models.Index(fields=["status"]),
            models.Index(fields=["category"]),
            models.Index(fields=["priority"]),
            models.Index(fields=["city"]),
            models.Index(fields=["created_at"]),
        ]

    def clean(self):
        super().clean()
        if self.budget is not None and self.budget < 0:
            raise ValidationError({"budget": "Project budget cannot be negative."})
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError({"end_date": "Target completion date cannot be earlier than start date."})
        if self.progress_percentage is not None and (self.progress_percentage < 0 or self.progress_percentage > 100):
            raise ValidationError({"progress_percentage": "Progress percentage must be between 0 and 100."})

    def save(self, *args, **kwargs):
        if not self.code:
            current_year = timezone.now().year
            short_id = uuid.uuid4().hex[:6].upper()
            city_prefix = self.city.name[:3].upper() if self.city else "GEN"
            self.code = f"PRJ-{current_year}-{city_prefix}-{short_id}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title} ({self.code})"


class ProjectHistory(models.Model):
    """
    Immutable historical audit log tracking project state transitions and feedback.
    """

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="history",
    )
    from_status = models.CharField(max_length=30, blank=True)
    to_status = models.CharField(max_length=30)
    action = models.CharField(max_length=50, help_text="Action performed (e.g. SUBMIT, APPROVE, REJECT, HOLD, EDIT).")
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    comments = models.TextField(blank=True, help_text="Decision notes, feedback, or justification.")
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Project History"
        verbose_name_plural = "Project Histories"
        ordering = ["-timestamp"]
        indexes = [
            models.Index(fields=["project", "timestamp"]),
        ]

    def __str__(self):
        actor = self.changed_by.username if self.changed_by else "System"
        return f"{self.project.code}: {self.from_status} -> {self.to_status} by {actor}"


class ProjectMilestone(models.Model):
    """
    Key delivery milestones for tracking project execution.
    """

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="milestones",
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    target_date = models.DateField(null=True, blank=True)
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    order = models.PositiveIntegerField(default=1)

    class Meta:
        verbose_name = "Project Milestone"
        verbose_name_plural = "Project Milestones"
        ordering = ["order", "target_date"]

    def __str__(self):
        status = "Done" if self.is_completed else "Pending"
        return f"[{status}] {self.project.code} - {self.title}"


class InfrastructureProposal(models.Model):
    """
    Municipal infrastructure proposal covering critical physical and digital systems.
    """

    class Category(models.TextChoices):
        TRANSPORTATION_ROADS = "TRANSPORTATION_ROADS", "Transportation and Roads"
        WATER_SUPPLY = "WATER_SUPPLY", "Water Supply"
        WASTE_MANAGEMENT = "WASTE_MANAGEMENT", "Waste Management"
        ENERGY_INFRASTRUCTURE = "ENERGY_INFRASTRUCTURE", "Energy Infrastructure"
        PUBLIC_INFRASTRUCTURE = "PUBLIC_INFRASTRUCTURE", "Public Infrastructure"
        GREEN_SPACES = "GREEN_SPACES", "Green Spaces"
        DRAINAGE_SANITATION = "DRAINAGE_SANITATION", "Drainage and Sanitation"
        URBAN_MOBILITY = "URBAN_MOBILITY", "Urban Mobility"

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        SUBMITTED = "SUBMITTED", "Submitted for Review"
        APPROVED = "APPROVED", "Approved"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        COMPLETED = "COMPLETED", "Completed"
        REJECTED = "REJECTED", "Rejected"

    title = models.CharField(max_length=200, help_text="Infrastructure proposal title.")
    city = models.ForeignKey(
        "core.City",
        on_delete=models.PROTECT,
        related_name="infrastructure_proposals",
        help_text="Target city jurisdiction.",
    )
    project = models.ForeignKey(
        Project,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="infrastructure_proposals",
        help_text="Associated overarching development project (optional).",
    )
    category = models.CharField(
        max_length=40,
        choices=Category.choices,
        default=Category.TRANSPORTATION_ROADS,
    )
    requirements = models.TextField(help_text="Engineering specifications, capacity, and materials needed.")
    estimated_budget = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0.00,
        help_text="Estimated capital expenditure.",
    )
    expected_outcomes = models.TextField(blank=True, help_text="Expected capacity increase, coverage, or metrics.")
    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="created_infrastructure_proposals",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Infrastructure Proposal"
        verbose_name_plural = "Infrastructure Proposals"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["city", "category"]),
            models.Index(fields=["status"]),
        ]

    def clean(self):
        super().clean()
        if self.estimated_budget is not None and self.estimated_budget < 0:
            raise ValidationError({"estimated_budget": "Estimated budget cannot be negative."})

    def __str__(self):
        return f"{self.title} ({self.get_category_display()} - {self.city.name})"


class SustainabilityInitiative(models.Model):
    """
    Municipal sustainability, ecological resilience, and carbon mitigation initiative.
    """

    class FocusArea(models.TextChoices):
        ENVIRONMENTAL_PROTECTION = "ENVIRONMENTAL_PROTECTION", "Environmental Protection"
        GREEN_INFRASTRUCTURE = "GREEN_INFRASTRUCTURE", "Green Infrastructure"
        RENEWABLE_ENERGY = "RENEWABLE_ENERGY", "Renewable Energy"
        WATER_CONSERVATION = "WATER_CONSERVATION", "Water Conservation"
        WASTE_REDUCTION = "WASTE_REDUCTION", "Waste Reduction"
        POLLUTION_REDUCTION = "POLLUTION_REDUCTION", "Pollution Reduction"
        ENERGY_EFFICIENCY = "ENERGY_EFFICIENCY", "Energy Efficiency"
        SUSTAINABLE_MOBILITY = "SUSTAINABLE_MOBILITY", "Sustainable Urban Mobility"

    class Status(models.TextChoices):
        PROPOSED = "PROPOSED", "Proposed"
        UNDER_REVIEW = "UNDER_REVIEW", "Under Review"
        ACTIVE = "ACTIVE", "Active / In Execution"
        ACHIEVED = "ACHIEVED", "Targets Achieved"
        DEFERRED = "DEFERRED", "Deferred"

    title = models.CharField(max_length=200, help_text="Initiative title.")
    city = models.ForeignKey(
        "core.City",
        on_delete=models.PROTECT,
        related_name="sustainability_initiatives",
        help_text="Target city jurisdiction.",
    )
    project = models.ForeignKey(
        Project,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sustainability_initiatives",
        help_text="Associated development project (optional).",
    )
    focus_area = models.CharField(
        max_length=40,
        choices=FocusArea.choices,
        default=FocusArea.ENVIRONMENTAL_PROTECTION,
    )
    description = models.TextField(help_text="Initiative overview and ecological scope.")
    targets = models.TextField(help_text="Explicit targets, emission milestones, or quantifiable metrics.")
    expected_benefits = models.TextField(help_text="Projected environmental, carbon reduction, or public health benefits.")
    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.PROPOSED,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="created_sustainability_initiatives",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Sustainability Initiative"
        verbose_name_plural = "Sustainability Initiatives"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["city", "focus_area"]),
            models.Index(fields=["status"]),
        ]

    def __str__(self):
        return f"{self.title} ({self.get_focus_area_display()} - {self.city.name})"
