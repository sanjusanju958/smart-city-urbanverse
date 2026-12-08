"""
UrbanVerse - Planning Forms
Phase 4 & Phase 5: Municipal Project Submission, Lifecycle Management,
Review Decision, Infrastructure Proposals, and Sustainability Initiatives.
"""

from django import forms
from django.db import models
from django.contrib.auth import get_user_model
from core.models import City, Department
from .models import (
    Project,
    ProjectMilestone,
    InfrastructureProposal,
    SustainabilityInitiative,
)

User = get_user_model()


class ProjectForm(forms.ModelForm):
    """
    Administrative form for creating and updating municipal projects.
    """

    class Meta:
        model = Project
        fields = [
            "title",
            "city",
            "department",
            "category",
            "priority",
            "budget",
            "start_date",
            "end_date",
            "location",
            "lead_planner",
            "problem_statement",
            "proposed_strategies",
            "description",
            "objectives",
            "target_benefits",
        ]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Smart Corridor Transit & EV Grid"}),
            "city": forms.Select(attrs={"class": "form-select"}),
            "department": forms.Select(attrs={"class": "form-select"}),
            "category": forms.Select(attrs={"class": "form-select"}),
            "priority": forms.Select(attrs={"class": "form-select"}),
            "budget": forms.NumberInput(attrs={"class": "form-control", "placeholder": "Budget in INR/standard currency", "min": "0", "step": "1000"}),
            "start_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "end_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "location": forms.TextInput(attrs={"class": "form-control", "placeholder": "Specific ward, corridor, or GPS zone"}),
            "lead_planner": forms.Select(attrs={"class": "form-select"}),
            "problem_statement": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Core urban challenge, infrastructure deficit, or zoning problem..."}),
            "proposed_strategies": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Proposed urban interventions, zoning adjustments, and execution methodology..."}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 4, "placeholder": "Detailed project scope and engineering overview..."}),
            "objectives": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Measurable goals and deliverables..."}),
            "target_benefits": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Citizen benefits, economic impact, emissions reduction..."}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["city"].queryset = City.objects.filter(is_active=True).order_by("name")
        self.fields["department"].queryset = Department.objects.filter(is_active=True).order_by("name")
        self.fields["department"].empty_label = "Select Department (Optional)"
        self.fields["lead_planner"].queryset = User.objects.filter(
            is_active=True,
            role__in=[User.Role.ADMIN, User.Role.PLANNER],
        ).order_by("first_name", "last_name", "username")
        self.fields["lead_planner"].empty_label = "Select Lead Planner (Optional)"

    def clean_budget(self):
        budget = self.cleaned_data.get("budget")
        if budget is not None and budget < 0:
            raise forms.ValidationError("Project budget cannot be negative.")
        return budget

    def clean(self):
        cleaned_data = super().clean()
        start = cleaned_data.get("start_date")
        end = cleaned_data.get("end_date")
        if start and end and end < start:
            self.add_error("end_date", "Target completion date cannot be earlier than start date.")
        return cleaned_data


class CityPlanningProposalForm(forms.ModelForm):
    """
    Planner form for drafting and submitting City Development Proposals.
    Restricts access to administrative fields (e.g. status cannot be set to APPROVED).
    """

    class Meta:
        model = Project
        fields = [
            "title",
            "city",
            "location",
            "department",
            "category",
            "priority",
            "budget",
            "start_date",
            "end_date",
            "problem_statement",
            "description",
            "objectives",
            "proposed_strategies",
            "target_benefits",
        ]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Waterfront Resiliency & Pedestrian Corridor"}),
            "city": forms.Select(attrs={"class": "form-select", "id": "proposalCitySelect"}),
            "location": forms.TextInput(attrs={"class": "form-control", "placeholder": "Specific ward, parcel, or zone"}),
            "department": forms.Select(attrs={"class": "form-select"}),
            "category": forms.Select(attrs={"class": "form-select"}),
            "priority": forms.Select(attrs={"class": "form-select"}),
            "budget": forms.NumberInput(attrs={"class": "form-control", "placeholder": "Estimated budget in ₹", "min": "0", "step": "1000"}),
            "start_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "end_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "problem_statement": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Define the core urban planning challenge or civic deficit..."}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 4, "placeholder": "Comprehensive development plan description and scope..."}),
            "objectives": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Clear, measurable milestones and delivery goals..."}),
            "proposed_strategies": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Interventions, zoning reforms, smart technologies, or civil works..."}),
            "target_benefits": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Projected citizen impact, economic growth, emissions mitigation..."}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["city"].queryset = City.objects.filter(is_active=True).order_by("name")
        self.fields["department"].queryset = Department.objects.filter(is_active=True).order_by("name")
        self.fields["department"].empty_label = "Select Department (Optional)"

    def clean_budget(self):
        budget = self.cleaned_data.get("budget")
        if budget is not None and budget < 0:
            raise forms.ValidationError("Estimated budget cannot be negative.")
        return budget

    def clean(self):
        cleaned_data = super().clean()
        start = cleaned_data.get("start_date")
        end = cleaned_data.get("end_date")
        if start and end and end < start:
            self.add_error("end_date", "Target completion date cannot be earlier than start date.")
        return cleaned_data


class PlannerProjectEditForm(forms.ModelForm):
    """
    Form for Planners to edit eligible draft projects, resubmit returned projects,
    or update progress percentage on approved/in-progress initiatives.
    """

    class Meta:
        model = Project
        fields = [
            "title",
            "city",
            "location",
            "department",
            "category",
            "priority",
            "budget",
            "progress_percentage",
            "start_date",
            "end_date",
            "problem_statement",
            "description",
            "objectives",
            "proposed_strategies",
            "target_benefits",
        ]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "city": forms.Select(attrs={"class": "form-select"}),
            "location": forms.TextInput(attrs={"class": "form-control"}),
            "department": forms.Select(attrs={"class": "form-select"}),
            "category": forms.Select(attrs={"class": "form-select"}),
            "priority": forms.Select(attrs={"class": "form-select"}),
            "budget": forms.NumberInput(attrs={"class": "form-control", "min": "0", "step": "1000"}),
            "progress_percentage": forms.NumberInput(attrs={"class": "form-control", "min": "0", "max": "100"}),
            "start_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "end_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "problem_statement": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
            "objectives": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "proposed_strategies": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "target_benefits": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["city"].queryset = City.objects.filter(is_active=True).order_by("name")
        self.fields["department"].queryset = Department.objects.filter(is_active=True).order_by("name")
        self.fields["department"].empty_label = "Select Department (Optional)"

        # If project is already approved or in progress, lock budget and core classification
        if self.instance and self.instance.status in (Project.Status.APPROVED, Project.Status.IN_PROGRESS):
            self.fields["city"].disabled = True
            self.fields["department"].disabled = True
            self.fields["category"].disabled = True
            self.fields["budget"].disabled = True

    def clean_progress_percentage(self):
        progress = self.cleaned_data.get("progress_percentage")
        if progress is not None and (progress < 0 or progress > 100):
            raise forms.ValidationError("Progress percentage must be between 0 and 100.")
        return progress

    def clean(self):
        cleaned_data = super().clean()
        start = cleaned_data.get("start_date")
        end = cleaned_data.get("end_date")
        if start and end and end < start:
            self.add_error("end_date", "Target completion date cannot be earlier than start date.")
        return cleaned_data


class InfrastructureProposalForm(forms.ModelForm):
    """
    Form for Planners to author and submit municipal infrastructure proposals.
    """

    class Meta:
        model = InfrastructureProposal
        fields = [
            "title",
            "city",
            "project",
            "category",
            "estimated_budget",
            "requirements",
            "expected_outcomes",
        ]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Central Aquifer Pumping & Sensor Network"}),
            "city": forms.Select(attrs={"class": "form-select"}),
            "project": forms.Select(attrs={"class": "form-select"}),
            "category": forms.Select(attrs={"class": "form-select"}),
            "estimated_budget": forms.NumberInput(attrs={"class": "form-control", "placeholder": "Estimated expenditure in ₹", "min": "0", "step": "1000"}),
            "requirements": forms.Textarea(attrs={"class": "form-control", "rows": 4, "placeholder": "Detailed engineering, capacity, spatial zoning, and materials specifications..."}),
            "expected_outcomes": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Deliverable outcomes, throughput capacity, population serviced..."}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["city"].queryset = City.objects.filter(is_active=True).order_by("name")
        self.fields["project"].queryset = Project.objects.exclude(status=Project.Status.REJECTED).order_by("title")
        self.fields["project"].empty_label = "Independent Proposal (No Overarching Project)"

    def clean_estimated_budget(self):
        budget = self.cleaned_data.get("estimated_budget")
        if budget is not None and budget < 0:
            raise forms.ValidationError("Budget cannot be negative.")
        return budget


class SustainabilityInitiativeForm(forms.ModelForm):
    """
    Form for Planners to author and track municipal sustainability initiatives.
    """

    class Meta:
        model = SustainabilityInitiative
        fields = [
            "title",
            "city",
            "project",
            "focus_area",
            "targets",
            "expected_benefits",
            "description",
        ]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Municipal Solar Canopy & Grid Feed-In"}),
            "city": forms.Select(attrs={"class": "form-select"}),
            "project": forms.Select(attrs={"class": "form-select"}),
            "focus_area": forms.Select(attrs={"class": "form-select"}),
            "targets": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Target metric, e.g. 15 MW renewable capacity, 25% emissions offset..."}),
            "expected_benefits": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Environmental, carbon reduction, and public health benefits..."}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 4, "placeholder": "Initiative scope, methodology, and ecological framework..."}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["city"].queryset = City.objects.filter(is_active=True).order_by("name")
        self.fields["project"].queryset = Project.objects.exclude(status=Project.Status.REJECTED).order_by("title")
        self.fields["project"].empty_label = "Independent Initiative (No Overarching Project)"


class ProjectReviewDecisionForm(forms.Form):
    """
    Form for administrative review and decisioning on project proposals.
    """

    class Decision(models.TextChoices):
        APPROVE = "APPROVE", "Approve Project Proposal"
        REJECT = "REJECT", "Reject Project Proposal"
        REQUEST_CHANGES = "REQUEST_CHANGES", "Request Changes / Revision"
        HOLD = "HOLD", "Place on Administrative Hold"
        RESUME = "RESUME", "Resume to Active Progress"

    decision = forms.ChoiceField(
        choices=Decision.choices,
        widget=forms.Select(attrs={"class": "form-select", "id": "decisionSelect"}),
        label="Review Decision",
    )
    comments = forms.CharField(
        widget=forms.Textarea(
            attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "Provide decision justification, compliance feedback, or mandatory revision notes...",
            }
        ),
        required=False,
        label="Administrative Feedback / Notes",
        help_text="Mandatory when rejecting a project or requesting changes.",
    )

    def clean(self):
        cleaned_data = super().clean()
        decision = cleaned_data.get("decision")
        comments = cleaned_data.get("comments", "").strip()

        if decision in (self.Decision.REJECT, self.Decision.REQUEST_CHANGES) and not comments:
            self.add_error("comments", "Detailed feedback is mandatory when rejecting a proposal or requesting changes.")

        return cleaned_data


class ProjectMilestoneForm(forms.ModelForm):
    """
    Form for adding and editing project delivery milestones.
    """

    class Meta:
        model = ProjectMilestone
        fields = ["title", "description", "target_date", "is_completed", "order"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "Milestone title"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 2, "placeholder": "Milestone deliverables..."}),
            "target_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "is_completed": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "order": forms.NumberInput(attrs={"class": "form-control", "min": 1, "value": 1}),
        }
