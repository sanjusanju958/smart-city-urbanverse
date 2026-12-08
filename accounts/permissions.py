"""
UrbanVerse - Role-Based Access Control (RBAC)
Server-side authorization decorators and mixins for securing platform views.
"""

from functools import wraps
from django.conf import settings
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.shortcuts import render
from django.contrib.auth.mixins import AccessMixin
from .models import User


def user_has_role(user, *roles) -> bool:
    """
    Checks if an active, authenticated user possesses one of the specified roles.
    Superusers automatically have access to all areas.
    """
    if not user.is_authenticated or not user.is_active:
        return False
    if user.is_superuser:
        return True
    return getattr(user, "role", None) in roles


def render_access_denied(request, required_roles=None, message=None):
    """
    Renders the custom access_denied.html template with HTTP 403 Forbidden.
    """
    context = {
        "required_roles": required_roles or [],
        "user_role": getattr(request.user, "role", None),
        "user_role_display": getattr(request.user, "get_role_display", lambda: "Unknown")(),
        "denial_message": message,
    }
    return render(request, "accounts/access_denied.html", context, status=403)


def role_required(*allowed_roles):
    """
    Decorator for views that checks whether a user is logged in, active,
    and has one of the allowed roles.

    - Unauthenticated users are redirected to LOGIN_URL with a `next` query parameter.
    - Inactive users are rejected with HTTP 403.
    - Authenticated users without the required role receive HTTP 403 Forbidden.
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(
                    request.get_full_path(),
                    login_url=settings.LOGIN_URL,
                )

            if not request.user.is_active:
                return render_access_denied(request, required_roles=allowed_roles)

            if not user_has_role(request.user, *allowed_roles):
                return render_access_denied(request, required_roles=allowed_roles)

            return view_func(request, *args, **kwargs)

        return _wrapped_view

    return decorator


# Convenience decorators for role-specific view protection
admin_required = role_required(User.Role.ADMIN)
planner_required = role_required(User.Role.ADMIN, User.Role.PLANNER)
analyst_required = role_required(User.Role.ADMIN, User.Role.ANALYST)
viewer_required = role_required(
    User.Role.ADMIN, User.Role.PLANNER, User.Role.ANALYST, User.Role.VIEWER
)
roles_required = role_required


class RoleRequiredMixin(AccessMixin):
    """
    CBV mixin that verifies the current user is active and has one of the allowed roles.
    """

    allowed_roles = ()

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()

        if not request.user.is_active or not user_has_role(request.user, *self.allowed_roles):
            return render_access_denied(request, required_roles=self.allowed_roles)

        return super().dispatch(request, *args, **kwargs)

