"""
Access control decorators for UrbanVerse Workspaces.
"""

from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages
from django.core.exceptions import PermissionDenied


def role_required(*allowed_roles):
    """
    Decorator requiring the user to be authenticated and possess one of the allowed roles.
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                messages.info(request, "Please log in to access your designated workspace.")
                return redirect(f"/login/?next={request.path}")

            user_role = getattr(request.user, "role", None)
            if request.user.is_superuser or user_role in allowed_roles:
                return view_func(request, *args, **kwargs)

            # User does not have the required role
            messages.error(request, f"Access restricted: Your account role ({request.user.get_role_display()}) does not have permission to view this workspace.")
            return redirect(f"/workspace/{user_role.lower()}/")
        return _wrapped_view
    return decorator

