"""
UrbanVerse - Reports Forms
Phase 6 & 7: Published Report Form.
"""

import os

from django import forms
from core.models import City
from .models import PublishedReport

ALLOWED_REPORT_EXTENSIONS = {".pdf", ".csv", ".xlsx"}
MAX_REPORT_FILE_BYTES = 25 * 1024 * 1024  # 25 MB


class PublishedReportForm(forms.ModelForm):
    """
    Form to publish verified municipal reports for citizen transparency.
    """

    class Meta:
        model = PublishedReport
        fields = [
            "title",
            "report_category",
            "city",
            "summary",
            "file",
            "is_public",
        ]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Annual Municipal Carbon Mitigation Report"}),
            "report_category": forms.Select(attrs={"class": "form-select"}),
            "city": forms.Select(attrs={"class": "form-select"}),
            "summary": forms.Textarea(attrs={"class": "form-control", "rows": 4, "placeholder": "Executive summary and policy implications..."}),
            "file": forms.FileInput(attrs={"class": "form-control"}),
            "is_public": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["city"].queryset = City.objects.filter(is_active=True).order_by("name")
        self.fields["city"].empty_label = "Universal / Cross-Municipal Report"

    def clean_file(self):
        uploaded = self.cleaned_data.get("file")
        # Nothing new uploaded (or an existing file is retained on edit).
        if not uploaded or not hasattr(uploaded, "size"):
            return uploaded
        ext = os.path.splitext(uploaded.name)[1].lower()
        if ext not in ALLOWED_REPORT_EXTENSIONS:
            raise forms.ValidationError(
                f"Unsupported file type '{ext or 'unknown'}'. Allowed types: PDF, CSV, XLSX."
            )
        if uploaded.size > MAX_REPORT_FILE_BYTES:
            raise forms.ValidationError("Report file exceeds the 25 MB size limit.")
        return uploaded
