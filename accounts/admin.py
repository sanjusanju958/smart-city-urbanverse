from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """
    Admin interface for custom UrbanVerse User model.
    Displays username, email, role, active status, and staff status.
    Provides filtering and editing capabilities for the role field.
    """

    list_display = ("username", "email", "role", "is_active", "is_staff")
    list_filter = ("role", "is_active", "is_staff")
    search_fields = ("username", "email", "first_name", "last_name")
    ordering = ("id",)

    fieldsets = BaseUserAdmin.fieldsets + (
        ("UrbanVerse Role", {"fields": ("role",)}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ("UrbanVerse Role", {"fields": ("role",)}),
    )
