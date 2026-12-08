"""
UrbanVerse - Analytics Forms
Phase 6: Urban Analytics Execution Form and Visualization Configuration.
"""

from django import forms
from core.models import City
from datahub.models import Dataset
from .models import AnalyticsModelRun


class AnalyticsRunForm(forms.ModelForm):
    """
    Form for Urban Analysts to trigger computational analytics on a dataset.
    """

    class Meta:
        model = AnalyticsModelRun
        fields = [
            "title",
            "domain",
            "dataset",
            "city",
            "is_published",
        ]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Q4 Peak Hour Arterial Congestion Study"}),
            "domain": forms.Select(attrs={"class": "form-select"}),
            "dataset": forms.Select(attrs={"class": "form-select"}),
            "city": forms.Select(attrs={"class": "form-select"}),
            "is_published": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["dataset"].queryset = Dataset.objects.exclude(status=Dataset.Status.FAILED).order_by("title")
        self.fields["city"].queryset = City.objects.filter(is_active=True).order_by("name")
        self.fields["city"].empty_label = "Auto-inherit from Dataset"

