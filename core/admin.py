from django.contrib import admin
from .models import City, Department, AuditLog, Notification


@admin.register(City)
class CityAdmin(admin.ModelAdmin):
    list_display = ("name", "state", "country", "population", "geographic_area", "development_status", "is_active")
    list_filter = ("development_status", "is_active", "country")
    search_fields = ("name", "state")


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "city", "head", "is_active")
    list_filter = ("is_active", "city")
    search_fields = ("name", "code")


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("timestamp", "user", "action_type", "module", "record_repr", "ip_address")
    list_filter = ("action_type", "module")
    search_fields = ("record_repr", "description", "user__username")
    readonly_fields = [f.name for f in AuditLog._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("recipient", "actor", "title", "notification_type", "is_read", "created_at")
    list_filter = ("notification_type", "is_read")
    search_fields = ("recipient__username", "title", "message")
