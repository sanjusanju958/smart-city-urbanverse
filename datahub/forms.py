"""
UrbanVerse - DataHub Forms
Phase 6: Dataset Upload, Validation Configuration, and Data Cleaning.
"""

from django import forms
from core.models import City
from .models import Dataset
from .services import validate_dataset_file


class DatasetUploadForm(forms.ModelForm):
    """
    Form for Urban Analysts to upload and register civic datasets.
    """

    class Meta:
        model = Dataset
        fields = [
            "title",
            "category",
            "city",
            "data_source",
            "description",
            "file",
            "is_public",
        ]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. North Arterial Corridor Traffic Sensor Feeds"}),
            "category": forms.Select(attrs={"class": "form-select"}),
            "city": forms.Select(attrs={"class": "form-select"}),
            "data_source": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Municipal Traffic Command Center / IoT Loop Sensors"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Contextual description, measurement units, frequency, and time range..."}),
            "file": forms.FileInput(attrs={"class": "form-control", "accept": ".csv, .xlsx"}),
            "is_public": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["city"].queryset = City.objects.filter(is_active=True).order_by("name")
        self.fields["city"].empty_label = "Universal / Cross-Municipal Dataset"

    def clean_file(self):
        uploaded_file = self.cleaned_data.get("file")
        if uploaded_file:
            validate_dataset_file(uploaded_file)
        return uploaded_file


class DatasetMetadataForm(DatasetUploadForm):
    """
    Edits descriptive metadata only; the underlying file is immutable
    (use cleaning to create a new version instead).
    """

    class Meta(DatasetUploadForm.Meta):
        fields = ["title", "category", "city", "data_source", "description", "is_public"]


class DataCleaningForm(forms.Form):
    """
    Configuration form for non-destructive data cleaning operations.
    """
    drop_duplicates = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
        label="Deduplicate Records (Remove Exact Duplicate Rows)",
    )
    missing_strategy = forms.ChoiceField(
        choices=[
            ("fill", "Impute Missing Values (Recommended)"),
            ("drop", "Drop Rows with Missing Values"),
            ("none", "Do Not Modify Missing Values"),
        ],
        initial="fill",
        widget=forms.Select(attrs={"class": "form-select"}),
        label="Missing Value Handling Strategy",
    )
    fill_method = forms.ChoiceField(
        choices=[
            ("median", "Median (Robust for skewed numerical distributions)"),
            ("mean", "Mean (Average value)"),
            ("zero", "Zero / Baseline (0 for numbers, 'Unknown' for categories)"),
        ],
        initial="median",
        widget=forms.Select(attrs={"class": "form-select"}),
        label="Numerical Imputation Method",
    )

