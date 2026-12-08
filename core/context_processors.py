"""
UrbanVerse - Core Template Context Processors
Injects role-based navigation, active breadcrumbs, and live database notification summaries.
"""

from django.utils.timesince import timesince
from .navigation import get_navigation_for_user


def navigation_context(request):
    """
    Supplies the active user's authorized navigation items and active state to the template context.
    """
    if not hasattr(request, "user") or not request.user.is_authenticated:
        return {
            "sidebar_nav": [],
            "unread_notifications_count": 0,
            "recent_notifications": [],
        }

    sidebar_nav = get_navigation_for_user(request.user, request.path)

    unread_count = 0
    recent_notifications = []

    try:
        from core.models import Notification
        qs = Notification.objects.filter(recipient=request.user)
        unread_count = qs.filter(is_read=False).count()
        icon_map = {
            "info": "bi-info-circle-fill",
            "success": "bi-check-circle-fill",
            "warning": "bi-exclamation-triangle-fill",
            "danger": "bi-shield-exclamation",
        }
        for n in qs.order_by("-created_at")[:5]:
            time_str = f"{timesince(n.created_at).split(',')[0]} ago"
            recent_notifications.append({
                "id": n.id,
                "title": n.title,
                "message": n.message,
                "time": time_str,
                "icon": icon_map.get(n.notification_type, "bi-bell-fill"),
                "type": "primary" if n.notification_type == "info" else n.notification_type,
                "unread": not n.is_read,
                "link": n.link or "",
            })
    except Exception:
        unread_count = 0
        recent_notifications = []

    return {
        "sidebar_nav": sidebar_nav,
        "unread_notifications_count": unread_count,
        "recent_notifications": recent_notifications,
    }
