from django.contrib import admin
from .models import ResourceRequest


@admin.register(ResourceRequest)
class ResourceRequestAdmin(admin.ModelAdmin):
    list_display = ("id", "event", "submitted_by", "budget_requested", "status", "submitted_at", "reviewed_by")
    list_filter = ("status", "submitted_at")
    search_fields = ("event__event_name", "submitted_by__username")
    readonly_fields = ("submitted_at", "reviewed_at")
