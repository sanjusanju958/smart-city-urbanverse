from django.contrib import admin
from .models import (
    Project,
    ProjectHistory,
    ProjectMilestone,
    InfrastructureProposal,
    SustainabilityInitiative,
)


class ProjectMilestoneInline(admin.TabularInline):
    model = ProjectMilestone
    extra = 1


class ProjectHistoryInline(admin.TabularInline):
    model = ProjectHistory
    extra = 0
    readonly_fields = ("from_status", "to_status", "action", "changed_by", "comments", "timestamp")
    can_delete = False


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("title", "code", "city", "department", "category", "status", "priority", "budget", "created_at")
    list_filter = ("status", "category", "priority", "city")
    search_fields = ("title", "code", "description")
    inlines = [ProjectMilestoneInline, ProjectHistoryInline]


@admin.register(ProjectHistory)
class ProjectHistoryAdmin(admin.ModelAdmin):
    list_display = ("project", "from_status", "to_status", "action", "changed_by", "timestamp")
    list_filter = ("action", "to_status")
    readonly_fields = [f.name for f in ProjectHistory._meta.fields]


@admin.register(ProjectMilestone)
class ProjectMilestoneAdmin(admin.ModelAdmin):
    list_display = ("project", "title", "target_date", "is_completed", "completed_at")
    list_filter = ("is_completed",)


@admin.register(InfrastructureProposal)
class InfrastructureProposalAdmin(admin.ModelAdmin):
    list_display = ("title", "city", "category", "status", "estimated_budget", "created_by", "created_at")
    list_filter = ("status", "category", "city")
    search_fields = ("title", "requirements")


@admin.register(SustainabilityInitiative)
class SustainabilityInitiativeAdmin(admin.ModelAdmin):
    list_display = ("title", "city", "focus_area", "status", "created_by", "created_at")
    list_filter = ("status", "focus_area", "city")
    search_fields = ("title", "description", "targets")
