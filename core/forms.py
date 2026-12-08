"""
UrbanVerse - Core Forms
Municipal City and Department Management Forms, plus Landing Auth forms.
"""

from django import forms
from django.contrib.auth import get_user_model
from .models import City, Department

User = get_user_model()


class CityForm(forms.ModelForm):
    """
    Form for creating and updating municipal jurisdictions.
    """

    class Meta:
        model = City
        fields = [
            "name",
            "state",
            "country",
            "population",
            "geographic_area",
            "development_status",
            "is_active",
            "description",
        ]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Neo Mumbai"}),
            "state": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Maharashtra"}),
            "country": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. India"}),
            "population": forms.NumberInput(attrs={"class": "form-control", "placeholder": "Total population", "min": 0}),
            "geographic_area": forms.NumberInput(attrs={"class": "form-control", "placeholder": "Area in sq km", "step": "0.01", "min": "0.01"}),
            "development_status": forms.Select(attrs={"class": "form-select"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 4, "placeholder": "Municipal profile, planning priorities, zoning..."}),
        }

    def clean_geographic_area(self):
        area = self.cleaned_data.get("geographic_area")
        if area is not None and area <= 0:
            raise forms.ValidationError("Geographic area must be greater than zero.")
        return area


class DepartmentForm(forms.ModelForm):
    """
    Form for creating and editing municipal departments.
    """

    class Meta:
        model = Department
        fields = [
            "name",
            "code",
            "city",
            "head",
            "is_active",
            "description",
        ]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Department of Smart Mobility"}),
            "code": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. MOBILITY"}),
            "city": forms.Select(attrs={"class": "form-select"}),
            "head": forms.Select(attrs={"class": "form-select"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Department mandate and project scope..."}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["city"].empty_label = "Jurisdiction-wide / All Cities"
        self.fields["head"].empty_label = "Select Department Head (Optional)"
        self.fields["head"].queryset = User.objects.filter(is_active=True).order_by("first_name", "last_name", "username")

    def clean_code(self):
        code = self.cleaned_data.get("code", "").strip().upper()
        if not code:
            raise forms.ValidationError("Department code is required.")
        if not all(c.isalnum() or c in ("_", "-") for c in code):
            raise forms.ValidationError("Code may only contain alphanumeric characters, hyphens, and underscores.")
        return code


class DepartmentAssignMemberForm(forms.Form):
    """
    Form to assign a user to a department.
    """

    user = forms.ModelChoiceField(
        queryset=User.objects.filter(is_active=True).order_by("username"),
        widget=forms.Select(attrs={"class": "form-select"}),
        label="Select Personnel",
        empty_label="Choose User...",
    )


class LoginForm(forms.Form):
    email = forms.CharField(
        label="Username or Email",
        widget=forms.TextInput(
            attrs={
                "class": "form-input",
                "placeholder": "name@example.com or username",
                "autocomplete": "username",
                "required": "true",
            }
        ),
    )
    password = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(
            attrs={
                "class": "form-input",
                "placeholder": "Enter your password",
                "autocomplete": "current-password",
                "required": "true",
            }
        ),
    )


class RegisterForm(forms.Form):
    ROLE_CHOICES = [
        ("VIEWER", "Public Citizen / Viewer (Open Transparency)"),
        ("PLANNER", "Government Planner (Urban Proposals & Corridors)"),
        ("ANALYST", "Urban Analyst (Data Hub & Predictive Analytics)"),
    ]

    full_name = forms.CharField(
        label="Full Name",
        max_length=150,
        widget=forms.TextInput(
            attrs={
                "class": "form-input",
                "placeholder": "e.g. Jane Doe",
                "autocomplete": "name",
                "required": "true",
            }
        ),
    )
    email = forms.EmailField(
        label="Email Address",
        max_length=255,
        widget=forms.EmailInput(
            attrs={
                "class": "form-input",
                "placeholder": "name@example.com",
                "autocomplete": "email",
                "required": "true",
            }
        ),
    )
    role = forms.ChoiceField(
        label="Designated Workspace Role",
        choices=ROLE_CHOICES,
        initial="VIEWER",
        widget=forms.Select(
            attrs={
                "class": "form-input",
                "required": "true",
            }
        ),
    )
    password = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(
            attrs={
                "class": "form-input",
                "placeholder": "Create a password (min 8 characters)",
                "autocomplete": "new-password",
                "required": "true",
            }
        ),
    )
    password_confirm = forms.CharField(
        label="Confirm Password",
        widget=forms.PasswordInput(
            attrs={
                "class": "form-input",
                "placeholder": "Re-enter your password",
                "autocomplete": "new-password",
                "required": "true",
            }
        ),
    )

    def clean_email(self):
        email = self.cleaned_data.get("email", "").strip().lower()
        if User.objects.filter(email=email).exists() or User.objects.filter(username=email).exists():
            raise forms.ValidationError("An account with this email address already exists.")
        return email

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        password_confirm = cleaned_data.get("password_confirm")

        if password and len(password) < 8:
            self.add_error("password", "Password must be at least 8 characters long.")

        if password and password_confirm and password != password_confirm:
            self.add_error("password_confirm", "Passwords do not match.")

        return cleaned_data
