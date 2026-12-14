from datetime import datetime
from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.core.exceptions import ObjectDoesNotExist, PermissionDenied, ValidationError
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.models import SocietyMember
from .forms import DecisionForm, EventChangeRequestForm, EventProposalForm
from .models import Event, EventChangeRequest, EventMembership, TeamMembershipRequest


def role_required(*roles):
    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def wrapped(request, *args, **kwargs):
            if request.user.is_superuser or request.user.is_staff or request.user.role not in roles:
                raise PermissionDenied("You do not have permission to access this page.")
            if request.user.role == SocietyMember.Role.HOD:
                profile = getattr(request.user, "hod_profile", None)
                if profile is None:
                    raise PermissionDenied("Your HOD account has not been configured. Contact the administrator.")
                try:
                    profile.department
                except Exception as exc:
                    from accounts.models import Department
                    if isinstance(exc, Department.DoesNotExist):
                        raise PermissionDenied("Your HOD account has not been assigned to a department.")
                    raise
            return view_func(request, *args, **kwargs)
        return wrapped
    return decorator


def _venue_conflict(form):
    data = form.cleaned_data
    start = datetime.combine(data["start_date"], data["start_time"])
    end = datetime.combine(data["end_date"], data["end_time"])
    candidates = Event.objects.filter(venue=data["venue"], status__in=[Event.Status.PENDING, Event.Status.APPROVED])
    for existing in candidates:
        old_start = datetime.combine(existing.start_date, existing.start_time)
        old_end = datetime.combine(existing.end_date, existing.end_time)
        if start < old_end and end > old_start:
            form.add_error("venue", f"This venue conflicts with '{existing.event_name}' ({existing.start_date} to {existing.end_date}).")
            return True
    return False


def _event_conflicts_with_another(event):
    start = datetime.combine(event.start_date, event.start_time)
    end = datetime.combine(event.end_date, event.end_time)
    candidates = Event.objects.filter(
        venue=event.venue, status__in=[Event.Status.PENDING, Event.Status.APPROVED]
    ).exclude(pk=event.pk)
    for existing in candidates:
        old_start = datetime.combine(existing.start_date, existing.start_time)
        old_end = datetime.combine(existing.end_date, existing.end_time)
        if start < old_end and end > old_start:
            return existing
    return None


@role_required(SocietyMember.Role.SOCIETY_MEMBER)
def home(request):
    events = Event.objects.filter(
        status=Event.Status.APPROVED, end_date__gte=timezone.localdate()
    ).select_related("department", "venue", "organizer").order_by("start_date", "start_time")
    from django.db.models import Count
    department_events = Event.objects.filter(department=request.user.department) if request.user.department_id else Event.objects.none()
    stats = {"upcoming": events.count(), "my_total": department_events.count(), "pending": department_events.filter(status=Event.Status.PENDING).count(), "approved": department_events.filter(status=Event.Status.APPROVED).count()}
    chart_data = [stats["approved"], stats["pending"], department_events.filter(status=Event.Status.REJECTED).count()]
    return render(request, "events/home.html", {"events": events, "event_submission_open": getattr(settings, "EVENT_SUBMISSION_OPEN", True), "stats": stats, "chart_data": chart_data})


@role_required(SocietyMember.Role.SOCIETY_MEMBER)
def my_events(request):
    events = Event.objects.filter(department=request.user.department).select_related(
        "venue", "department", "organizer"
    ).order_by("-submitted_at")
    memberships = EventMembership.objects.filter(member=request.user).select_related("event")
    stats = {"total": events.count(), "pending": events.filter(status=Event.Status.PENDING).count(), "approved": events.filter(status=Event.Status.APPROVED).count(), "rejected": events.filter(status=Event.Status.REJECTED).count()}
    return render(request, "events/myevents.html", {"events": events, "memberships": memberships, "event_submission_open": getattr(settings, "EVENT_SUBMISSION_OPEN", True), "stats": stats, "chart_data": [stats["approved"], stats["pending"], stats["rejected"]]})


@role_required(SocietyMember.Role.SOCIETY_MEMBER)
def submit_event(request):
    if not getattr(settings, "EVENT_SUBMISSION_OPEN", True):
        messages.warning(request, "Event proposal submission is currently closed by the administrator.")
        return redirect("home")
    if not request.user.department:
        messages.error(request, "Your account must be assigned to a department before submitting an event.")
        return redirect("profile")
    form = EventProposalForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if not _venue_conflict(form):
            with transaction.atomic():
                event = form.save(commit=False)
                event.department = request.user.department
                event.organizer = request.user
                event.save()
                EventMembership.objects.create(member=request.user, event=event, role=EventMembership.Role.ORGANIZER)
            messages.success(request, "Your event proposal has been sent to your HOD for review.")
            return redirect("my_events")
    return render(request, "events/submit_event.html", {"form": form})


@role_required(SocietyMember.Role.SOCIETY_MEMBER)
def event_detail(request, pk):
    event = get_object_or_404(Event.objects.select_related("department", "venue", "organizer"), pk=pk)
    # Non-public proposals are visible only to their organizer. Department
    # membership is not an authorization boundary for draft/pending/rejected data.
    if event.status != Event.Status.APPROVED and event.organizer_id != request.user.id:
        from django.http import Http404
        raise Http404
    is_member = EventMembership.objects.filter(event=event, member=request.user).exists()
    own_request = TeamMembershipRequest.objects.filter(event=event, member=request.user).first()
    return render(request, "events/event_detail.html", {"event": event, "is_member": is_member, "own_request": own_request})


@role_required(SocietyMember.Role.SOCIETY_MEMBER)
def apply_to_event(request, pk):
    event = get_object_or_404(Event, pk=pk, status=Event.Status.APPROVED)
    if request.method != "POST":
        return redirect("event_detail", pk=pk)
    if event.organizer_id == request.user.id or EventMembership.objects.filter(event=event, member=request.user).exists():
        messages.info(request, "You are already part of this event.")
    else:
        membership_request, created = TeamMembershipRequest.objects.get_or_create(
            event=event, member=request.user,
            defaults={"message": request.POST.get("message", "")},
        )
        if not created and membership_request.status == TeamMembershipRequest.Status.REJECTED:
            membership_request.status = TeamMembershipRequest.Status.PENDING
            membership_request.message = request.POST.get("message", "")
            membership_request.submitted_at = timezone.now()
            membership_request.save(update_fields=["status", "message", "submitted_at"])
        messages.success(request, "Your team membership request has been sent to the organizer.")
    return redirect("event_detail", pk=pk)


@role_required(SocietyMember.Role.SOCIETY_MEMBER)
def manage_team(request, pk):
    event = get_object_or_404(Event, pk=pk, organizer=request.user, status=Event.Status.APPROVED)
    requests = event.team_requests.filter(status=TeamMembershipRequest.Status.PENDING).select_related("member")
    if request.method == "POST":
        decision = request.POST.get("decision")
        if decision not in ("accept", "reject"):
            messages.error(request, "Choose a valid team request decision.")
            return redirect("manage_team", pk=pk)
        try:
            with transaction.atomic():
                req = get_object_or_404(
                    TeamMembershipRequest.objects.select_for_update().select_related("member"),
                    pk=request.POST.get("request_id"), event=event,
                    status=TeamMembershipRequest.Status.PENDING,
                )
                if decision == "accept":
                    EventMembership.objects.get_or_create(
                        event=event, member=req.member,
                        defaults={"role": EventMembership.Role.TEAM_MEMBER},
                    )
                    req.status = TeamMembershipRequest.Status.ACCEPTED
                else:
                    req.status = TeamMembershipRequest.Status.REJECTED
                req.save(update_fields=["status"])
        except TeamMembershipRequest.DoesNotExist:
            messages.warning(request, "This team request has already been processed.")
            return redirect("manage_team", pk=pk)
        if decision == "accept":
            messages.success(request, f"{req.member.username} has been added to the event team.")
        else:
            messages.success(request, "The team request was rejected.")
        return redirect("manage_team", pk=pk)
    return render(request, "events/manage_team.html", {"event": event, "requests": requests, "members": event.memberships.select_related("member")})


@role_required(SocietyMember.Role.SOCIETY_MEMBER)
def request_event_change(request, pk):
    event = get_object_or_404(Event, pk=pk, organizer=request.user, status=Event.Status.APPROVED)
    form = EventChangeRequestForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if event.change_requests.filter(status=EventChangeRequest.Status.PENDING).exists():
            messages.error(request, "Resolve the pending change request before submitting another.")
        else:
            change = form.save(commit=False)
            change.event = event
            change.requested_by = request.user
            change.save()
            messages.success(request, "Your single-field change request has been sent to the HOD.")
            return redirect("event_detail", pk=event.pk)
    return render(request, "events/change_request.html", {"event": event, "form": form})


@role_required(SocietyMember.Role.HOD)
def hod_dashboard(request):
    department = request.user.hod_profile.department
    pending_events = Event.objects.filter(department=department, status=Event.Status.PENDING).select_related("organizer", "venue")
    pending_changes = EventChangeRequest.objects.filter(event__department=department, status=EventChangeRequest.Status.PENDING).select_related("event", "requested_by")
    all_events = Event.objects.filter(department=department)
    stats = {"total": all_events.count(), "pending": pending_events.count(), "approved": all_events.filter(status=Event.Status.APPROVED).count(), "rejected": all_events.filter(status=Event.Status.REJECTED).count()}
    return render(request, "events/hod_dashboard.html", {"department": department, "pending_events": pending_events, "pending_changes": pending_changes, "stats": stats, "chart_data": [stats["approved"], stats["pending"], stats["rejected"]]})


@role_required(SocietyMember.Role.HOD)
def review_event(request, pk):
    department = request.user.hod_profile.department
    event = get_object_or_404(Event, pk=pk, department=department, status=Event.Status.PENDING)
    form = DecisionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        decision = request.POST.get("decision")
        if decision not in ("approve", "reject"):
            messages.error(request, "Invalid decision.")
        else:
            with transaction.atomic():
                event = get_object_or_404(
                    Event.objects.select_for_update(), pk=pk, department=department,
                    status=Event.Status.PENDING,
                )
                if decision == "approve":
                    conflict = _event_conflicts_with_another(event)
                    if conflict:
                        messages.error(request, f"This event conflicts with {conflict.event_name} at the selected venue.")
                        return redirect("hod_dashboard")
                event.status = Event.Status.APPROVED if decision == "approve" else Event.Status.REJECTED
                event.hod_note = form.cleaned_data["decision_note"]
                event.reviewed_by = request.user
                event.reviewed_at = timezone.now()
                event.save(update_fields=["status", "hod_note", "reviewed_by", "reviewed_at"])
            messages.success(request, f"Event '{event.event_name}' has been {event.get_status_display().lower()}.")
            return redirect("hod_dashboard")
    return render(request, "events/review_event.html", {"item": event, "form": form, "kind": "event"})


@role_required(SocietyMember.Role.HOD)
def review_change_request(request, pk):
    department = request.user.hod_profile.department
    change = get_object_or_404(
        EventChangeRequest.objects.select_related("event", "requested_by"),
        pk=pk, event__department=department, status=EventChangeRequest.Status.PENDING,
    )
    form = DecisionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        decision = request.POST.get("decision")
        if decision not in ("approve", "reject"):
            messages.error(request, "Invalid decision.")
            return redirect("hod_dashboard")
        try:
            with transaction.atomic():
                change = get_object_or_404(
                    EventChangeRequest.objects.select_for_update().select_related("event"),
                    pk=pk, event__department=department,
                    status=EventChangeRequest.Status.PENDING,
                )
                if decision == "approve":
                    event = Event.objects.select_for_update().get(pk=change.event_id)
                    field = change.field_name
                    value = change.proposed_value
                    if field in ("start_date", "end_date"):
                        from datetime import date
                        value = date.fromisoformat(value)
                    elif field in ("start_time", "end_time"):
                        from datetime import time
                        value = time.fromisoformat(value)
                    elif field == "expected_number_attendees":
                        value = int(value)
                    elif field == "venue":
                        from .models import Venue
                        value = Venue.objects.get(pk=int(value), is_active=True)
                    setattr(event, field, value)
                    event.full_clean()
                    conflict = _event_conflicts_with_another(event)
                    if conflict:
                        raise ValidationError(f"The proposed change conflicts with {conflict.event_name}.")
                    event.save()
                    change.event = event
                    change.status = EventChangeRequest.Status.APPROVED
                else:
                    change.status = EventChangeRequest.Status.REJECTED
                change.reviewed_by = request.user
                change.reviewed_at = timezone.now()
                change.decision_note = form.cleaned_data["decision_note"]
                change.save(update_fields=["status", "reviewed_by", "reviewed_at", "decision_note"])
        except (ValueError, TypeError, ValidationError, ObjectDoesNotExist) as exc:
            messages.error(request, f"The proposed value cannot be applied: {exc}. The request remains pending.")
            return redirect("hod_dashboard")
        messages.success(request, "The change request has been processed.")
        return redirect("hod_dashboard")
    return render(request, "events/review_event.html", {"item": change, "form": form, "kind": "change"})
