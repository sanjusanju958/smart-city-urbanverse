from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """
    Custom User model for UrbanVerse smart city planning platform.
    Extends AbstractUser to include role-based access control.
    """

    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        PLANNER = "PLANNER", "Government Planner"
        ANALYST = "ANALYST", "Urban Analyst"
        VIEWER = "VIEWER", "Viewer"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.VIEWER,
        help_text="Designated role of the user within UrbanVerse.",
    )

    class Meta:
        verbose_name = "User"
        verbose_name_plural = "Users"
        ordering = ["id"]

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
