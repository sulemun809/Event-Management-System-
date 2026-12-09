from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from functools import wraps

from accounts.models import SocietyMember
from events.models import Event
from events.forms import DecisionForm, MinuteSheetForm
from .models import ResourceRequest


def role_required(*roles):
    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def wrapped(request, *args, **kwargs):
            if request.user.is_superuser or request.user.is_staff or request.user.role not in roles:
                messages.error(request, "You do not have permission to access that page.")
                return redirect("dashboard")
            if request.user.role == SocietyMember.Role.EWING and getattr(request.user, "ewing_profile", None) is None:
                messages.error(request, "Your E-Wing account has not been configured. Contact the administrator.")
                return redirect("login")
            return view_func(request, *args, **kwargs)
        return wrapped
    return decorator


@role_required(SocietyMember.Role.SOCIETY_MEMBER)
def create_minute_sheet(request, event_id):
    event = get_object_or_404(Event, pk=event_id, organizer=request.user, status=Event.Status.APPROVED)
    form = MinuteSheetForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        ResourceRequest.objects.create(
            event=event,
            submitted_by=request.user,
            facilities_requested=form.cleaned_data["facilities_requested"],
            budget_requested=form.cleaned_data["budget_requested"],
            justification=form.cleaned_data["justification"],
        )
        messages.success(request, "Your Minute Sheet has been sent to E-Wing for review.")
        return redirect("event_detail", pk=event.pk)
    return render(request, "resources/create_minute_sheet.html", {"event": event, "form": form})


@role_required(SocietyMember.Role.EWING)
def ewing_dashboard(request):
    pending = ResourceRequest.objects.filter(status=ResourceRequest.Status.PENDING).select_related("event", "submitted_by", "event__department")
    processed = ResourceRequest.objects.exclude(status=ResourceRequest.Status.PENDING).select_related("event", "submitted_by", "reviewed_by")[:30]
    return render(request, "resources/ewing_dashboard.html", {"pending": pending, "processed": processed})


@role_required(SocietyMember.Role.EWING)
def review_minute_sheet(request, pk):
    sheet = get_object_or_404(ResourceRequest.objects.select_related("event", "submitted_by"), pk=pk, status=ResourceRequest.Status.PENDING)
    form = DecisionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        decision = request.POST.get("decision")
        if decision not in ("approve", "reject"):
            messages.error(request, "Invalid decision.")
        else:
            sheet.status = ResourceRequest.Status.APPROVED if decision == "approve" else ResourceRequest.Status.REJECTED
            sheet.reviewed_by = request.user
            sheet.reviewed_at = timezone.now()
            sheet.decision_note = form.cleaned_data["decision_note"]
            sheet.save(update_fields=["status", "reviewed_by", "reviewed_at", "decision_note"])
            messages.success(request, f"Minute Sheet #{sheet.pk} has been {sheet.get_status_display().lower()}.")
            return redirect("ewing_dashboard")
    return render(request, "resources/review_minute_sheet.html", {"sheet": sheet, "form": form})
