from django.conf import settings
from django.db import models
from django.db.models import Q
from django.core.exceptions import ValidationError
from accounts.models import Department


class Venue(models.Model):
    venue_name = models.CharField(max_length=60, unique=True)
    capacity = models.PositiveIntegerField()
    building = models.CharField(max_length=60)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.venue_name} ({self.building})"


class Event(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending HOD Approval"
        APPROVED = "approved", "Approved by HOD"
        REJECTED = "rejected", "Rejected by HOD"

    event_name = models.CharField(max_length=100)
    description = models.TextField()
    start_date = models.DateField()
    end_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    expected_number_attendees = models.PositiveIntegerField()
    venue = models.ForeignKey(Venue, on_delete=models.PROTECT, related_name="events")
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name="events")
    organizer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="organized_events"
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="reviewed_events",
    )
    hod_note = models.TextField(blank=True)

    class Meta:
        ordering = ["start_date", "start_time"]

    def clean(self):
        errors = {}
        if self.start_date and self.end_date and self.end_date < self.start_date:
            errors["end_date"] = "End date cannot be before start date."
        if self.start_date and self.end_date and self.start_date == self.end_date and self.start_time and self.end_time and self.end_time <= self.start_time:
            errors["end_time"] = "For a single-day event, end time must be later than start time."
        if self.venue_id and self.expected_number_attendees and self.expected_number_attendees > self.venue.capacity:
            errors["expected_number_attendees"] = f"The selected venue capacity is {self.venue.capacity}."
        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return self.event_name


class EventMembership(models.Model):
    class Role(models.TextChoices):
        ORGANIZER = "organizer", "Event Organizer"
        TEAM_MEMBER = "team_member", "Team Member"

    member = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="event_memberships")
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="memberships")
    role = models.CharField(max_length=20, choices=Role.choices)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["member", "event"], name="unique_member_per_event"),
            models.UniqueConstraint(fields=["event"], condition=Q(role="organizer"), name="one_organizer_per_event"),
        ]

    def __str__(self):
        return f"{self.member} — {self.event} ({self.get_role_display()})"


class TeamMembershipRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACCEPTED = "accepted", "Accepted"
        REJECTED = "rejected", "Rejected"

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="team_requests")
    member = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="team_requests")
    message = models.TextField(blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["event", "member"], name="unique_team_request_per_member_event")]
        ordering = ["-submitted_at"]

    def __str__(self):
        return f"{self.member} → {self.event}"


class EventChangeRequest(models.Model):
    class Field(models.TextChoices):
        EVENT_NAME = "event_name", "Event name"
        DESCRIPTION = "description", "Description"
        START_DATE = "start_date", "Start date"
        END_DATE = "end_date", "End date"
        START_TIME = "start_time", "Start time"
        END_TIME = "end_time", "End time"
        ATTENDEES = "expected_number_attendees", "Expected attendees"
        VENUE = "venue", "Venue"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending HOD Approval"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="change_requests")
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="event_change_requests")
    field_name = models.CharField(max_length=40, choices=Field.choices)
    proposed_value = models.TextField()
    reason = models.TextField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="reviewed_change_requests")
    decision_note = models.TextField(blank=True)

    class Meta:
        ordering = ["-submitted_at"]

    def __str__(self):
        return f"Change to {self.event}: {self.get_field_name_display()}"
