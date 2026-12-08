"""
UrbanVerse - Authentication and User Management Forms
Phase 2: Secure forms with Bootstrap 5 styling and validation.
"""

from django import forms
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db.models import Q

User = get_user_model()


class LoginForm(forms.Form):
    """
    Authentication form supporting login via either Username or Email.
    Includes a 'remember_me' control for persistent sessions.
    """

    username_or_email = forms.CharField(
        label="Username or Email",
        max_length=150,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "Enter username or email address",
                "autocomplete": "username",
                "autofocus": True,
            }
        ),
    )
    password = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "placeholder": "Enter your password",
                "autocomplete": "current-password",
                "id": "id_password",
            }
        ),
    )
    remember_me = forms.BooleanField(
        label="Remember this device for 14 days",
        required=False,
        widget=forms.CheckboxInput(
            attrs={"class": "form-check-input", "id": "remember_me"}
        ),
    )

    def clean(self):
        cleaned_data = super().clean()
        identifier = cleaned_data.get("username_or_email")
        password = cleaned_data.get("password")

        if not identifier or not password:
            return cleaned_data

        identifier = identifier.strip()

        # Resolve user candidate by username or email
        user_candidate = User.objects.filter(
            Q(username__iexact=identifier) | Q(email__iexact=identifier)
        ).first()

        if user_candidate and user_candidate.check_password(password):
            if not user_candidate.is_active:
                raise ValidationError(
                    "This account is deactivated. Please contact your system administrator."
                )
            self.user_cache = user_candidate
            return cleaned_data

        raise ValidationError(
            "Invalid credentials. Please verify your username/email and password."
        )

    def get_user(self):
        return getattr(self, "user_cache", None)


class AdminUserCreationForm(forms.ModelForm):
    """
    Form for Administrator user creation within the UrbanVerse User Management interface.
    """

    password = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(
            attrs={"class": "form-control", "placeholder": "Minimum 8 characters"}
        ),
        help_text="Password must be at least 8 characters long and cannot be entirely numeric.",
    )
    password_confirm = forms.CharField(
        label="Confirm Password",
        widget=forms.PasswordInput(
            attrs={"class": "form-control", "placeholder": "Re-enter password"}
        ),
    )

    class Meta:
        model = User
        fields = [
            "username",
            "email",
            "first_name",
            "last_name",
            "role",
            "is_active",
        ]
        widgets = {
            "username": forms.TextInput(attrs={"class": "form-control", "placeholder": "unique_username"}),
            "email": forms.EmailInput(attrs={"class": "form-control", "placeholder": "user@urbanverse.local"}),
            "first_name": forms.TextInput(attrs={"class": "form-control", "placeholder": "First name"}),
            "last_name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Last name"}),
            "role": forms.Select(attrs={"class": "form-select"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def clean_email(self):
        email = self.cleaned_data.get("email")
        if email and User.objects.filter(email__iexact=email).exists():
            raise ValidationError("A user with this email address already exists.")
        return email

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        password_confirm = cleaned_data.get("password_confirm")

        if password and password_confirm:
            if password != password_confirm:
                self.add_error("password_confirm", "Passwords do not match.")
            else:
                validate_password(password)

        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user


class AdminUserEditForm(forms.ModelForm):
    """
    Form for Administrator updating of an existing user account.
    """

    class Meta:
        model = User
        fields = [
            "username",
            "email",
            "first_name",
            "last_name",
            "role",
            "is_active",
        ]
        widgets = {
            "username": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "first_name": forms.TextInput(attrs={"class": "form-control"}),
            "last_name": forms.TextInput(attrs={"class": "form-control"}),
            "role": forms.Select(attrs={"class": "form-select"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def clean_email(self):
        email = self.cleaned_data.get("email")
        if email:
            existing = User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk)
            if existing.exists():
                raise ValidationError("Another user with this email address already exists.")
        return email


class ProfileEditForm(forms.ModelForm):
    """
    Self-service form for a signed-in user to update their own contact details.
    Username and role are deliberately not editable here.
    """

    class Meta:
        model = User
        fields = ["first_name", "last_name", "email"]
        widgets = {
            "first_name": forms.TextInput(attrs={"class": "form-control"}),
            "last_name": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
        }

    def clean_email(self):
        email = (self.cleaned_data.get("email") or "").strip()
        if not email:
            raise ValidationError("An email address is required.")
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise ValidationError("Another user with this email address already exists.")
        return email


class CustomPasswordChangeForm(PasswordChangeForm):
    """
    Bootstrap 5 styled password change form for authenticated users.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"
