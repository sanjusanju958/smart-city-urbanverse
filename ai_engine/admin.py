from django.contrib import admin
from .models import AIInteraction


@admin.register(AIInteraction)
class AIInteractionAdmin(admin.ModelAdmin):
    list_display = ("created_at", "module", "model_name", "status", "total_tokens", "response_time_ms", "user")
    list_filter = ("status", "module", "model_name")
    search_fields = ("module", "prompt_preview", "user__username")
    readonly_fields = [f.name for f in AIInteraction._meta.fields]
