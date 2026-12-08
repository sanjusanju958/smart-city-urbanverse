"""
UrbanVerse - Authentication and Role Redirection Services
Centralized logic for role-based navigation and authentication utilities.
"""

from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme


# Canonical dashboard routing map based on User.Role choices
ROLE_DASHBOARD_ROUTES = {
    "ADMIN": "accounts:admin_dashboard",
    "PLANNER": "accounts:planner_dashboard",
    "ANALYST": "accounts:analyst_dashboard",
    "VIEWER": "accounts:viewer_dashboard",
}


def get_dashboard_url_for_role(role_name: str) -> str:
    """
    Returns the resolved URL for the given role's dashboard.
    Defaults to the Viewer dashboard if the role is unrecognized.
    """
    route_name = ROLE_DASHBOARD_ROUTES.get(role_name, "accounts:viewer_dashboard")
    return reverse(route_name)


def get_dashboard_redirect_url(user, request=None, next_url: str = None) -> str:
    """
    Determines the appropriate redirection URL for an authenticated user.
    - If a safe `next` parameter is provided and valid, it is honored.
    - Otherwise, redirects to the role-specific dashboard.
    """
    if next_url and request:
        is_safe = url_has_allowed_host_and_scheme(
            url=next_url,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        )
        if is_safe:
            return next_url

    role = getattr(user, "role", "VIEWER")
    return get_dashboard_url_for_role(role)

