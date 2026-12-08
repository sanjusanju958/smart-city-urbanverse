"""
UrbanVerse - Core Services
Phase 4: Audit Logging and Municipal Notifications Engine.
"""

from django.core.exceptions import ValidationError
from .models import AuditLog, Notification


def get_client_ip(request):
    """
    Extract client IP address from HTTP request headers.
    """
    if not request:
        return None
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        ip = x_forwarded_for.split(",")[0].strip()
    else:
        ip = request.META.get("REMOTE_ADDR")
    return ip


def log_audit_action(
    action_type: str,
    module: str,
    description: str,
    user=None,
    record_id: str = "",
    record_repr: str = "",
    request=None,
):
    """
    Create an immutable audit log entry.
    """
    ip = get_client_ip(request) if request else None
    if user is None and request and hasattr(request, "user") and request.user.is_authenticated:
        user = request.user

    return AuditLog.objects.create(
        user=user,
        action_type=action_type,
        module=module,
        record_id=str(record_id),
        record_repr=str(record_repr)[:255],
        description=description,
        ip_address=ip,
    )


def create_notification(
    recipient,
    title: str,
    message: str,
    actor=None,
    notification_type: str = Notification.NotificationType.INFO,
    link: str = "",
):
    """
    Dispatch an in-app notification to a user.
    """
    if not recipient:
        return None
    return Notification.objects.create(
        recipient=recipient,
        actor=actor,
        title=title,
        message=message,
        notification_type=notification_type,
        link=link,
    )

