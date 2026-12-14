from django.contrib import admin
from .models import Event, EventChangeRequest, EventMembership, TeamMembershipRequest, Venue


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("event_name", "department", "organizer", "venue", "start_date", "status")
    list_filter = ("status", "department", "start_date")
    search_fields = ("event_name", "organizer__username")
    readonly_fields = ("submitted_at", "reviewed_at")

admin.site.register(Venue)
admin.site.register(EventMembership)
admin.site.register(TeamMembershipRequest)
admin.site.register(EventChangeRequest)
