from django.conf import settings
from django.db import models


class ResourceRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending E-Wing Review"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    event = models.ForeignKey("events.Event", on_delete=models.CASCADE, related_name="resource_requests")
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="resource_requests")
    facilities_requested = models.TextField()
    budget_requested = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    justification = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="reviewed_resource_requests")
    decision_note = models.TextField(blank=True)

    class Meta:
        ordering = ["-submitted_at"]

    def __str__(self):
        return f"Minute Sheet #{self.pk} — {self.event.event_name}"
