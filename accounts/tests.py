from datetime import date, time, timedelta
from decimal import Decimal
from django.test import TestCase
from django.urls import reverse
from accounts.models import Department, EwingMember, HOD, SocietyMember
from events.models import Event, Venue
from resources.models import ResourceRequest


class ApprovalWorkflowTests(TestCase):
    def setUp(self):
        self.member = SocietyMember.objects.create_user(
            username="organizer", password="Test-pass-123", role=SocietyMember.Role.SOCIETY_MEMBER,
            first_name="Event", last_name="Organizer",
        )
        self.hod_user = SocietyMember.objects.create_user(
            username="department-hod", password="Test-pass-123", role=SocietyMember.Role.HOD,
        )
        self.hod = HOD.objects.create(user=self.hod_user, name="Department HOD")
        self.department = Department.objects.create(name="Software Engineering", hod=self.hod)
        self.member.department = self.department
        self.member.save(update_fields=["department"])
        self.ewing_user = SocietyMember.objects.create_user(
            username="ewing-reviewer", password="Test-pass-123", role=SocietyMember.Role.EWING,
        )
        EwingMember.objects.create(user=self.ewing_user, display_name="E-Wing Reviewer")
        self.venue = Venue.objects.create(venue_name="Main Hall", capacity=300, building="Main Block")

    def test_society_member_to_hod_to_ewing_workflow(self):
        self.client.login(username="organizer", password="Test-pass-123")
        self.assertEqual(self.client.get(reverse("home")).status_code, 200)
        self.assertEqual(self.client.get(reverse("my_events")).status_code, 200)
        proposal_url = reverse("submit_event")
        response = self.client.post(proposal_url, {
            "event_name": "Engineering Expo", "description": "Annual engineering showcase.",
            "start_date": (date.today() + timedelta(days=10)).isoformat(),
            "end_date": (date.today() + timedelta(days=10)).isoformat(),
            "start_time": "10:00", "end_time": "15:00",
            "expected_number_attendees": 120, "venue": self.venue.pk,
        })
        self.assertRedirects(response, reverse("my_events"))
        event = Event.objects.get(event_name="Engineering Expo")
        self.assertEqual(event.status, Event.Status.PENDING)
        self.assertEqual(event.organizer, self.member)

        self.client.logout()
        self.client.login(username="department-hod", password="Test-pass-123")
        self.assertEqual(self.client.get(reverse("hod_dashboard")).status_code, 200)
        self.assertEqual(self.client.get(reverse("review_event", args=[event.pk])).status_code, 200)
        response = self.client.post(reverse("review_event", args=[event.pk]), {
            "decision": "approve", "decision_note": "Approved by the department."
        })
        self.assertRedirects(response, reverse("hod_dashboard"))
        event.refresh_from_db()
        self.assertEqual(event.status, Event.Status.APPROVED)

        self.client.logout()
        self.client.login(username="organizer", password="Test-pass-123")
        self.assertEqual(self.client.get(reverse("event_detail", args=[event.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse("request_event_change", args=[event.pk])).status_code, 200)
        response = self.client.post(reverse("request_event_change", args=[event.pk]), {
            "field_name": "event_name", "proposed_value": "Software Engineering Expo",
            "reason": "The organizing committee approved the updated title.",
        })
        self.assertRedirects(response, reverse("event_detail", args=[event.pk]))
        change = event.change_requests.get()

        self.client.logout()
        self.client.login(username="department-hod", password="Test-pass-123")
        self.assertEqual(self.client.get(reverse("review_change_request", args=[change.pk])).status_code, 200)
        response = self.client.post(reverse("review_change_request", args=[change.pk]), {
            "decision": "approve", "decision_note": "Title change approved."
        })
        self.assertRedirects(response, reverse("hod_dashboard"))
        event.refresh_from_db()
        self.assertEqual(event.event_name, "Software Engineering Expo")

        self.client.logout()
        self.client.login(username="organizer", password="Test-pass-123")
        self.assertEqual(self.client.get(reverse("create_minute_sheet", args=[event.pk])).status_code, 200)
        response = self.client.post(reverse("create_minute_sheet", args=[event.pk]), {
            "facilities_requested": "Projector, microphones and 30 chairs.",
            "budget_requested": "25000.00", "justification": "Required for the expo."
        })
        self.assertRedirects(response, reverse("event_detail", args=[event.pk]))
        sheet = ResourceRequest.objects.get(event=event)
        self.assertEqual(sheet.status, ResourceRequest.Status.PENDING)

        self.client.logout()
        self.client.login(username="ewing-reviewer", password="Test-pass-123")
        self.assertEqual(self.client.get(reverse("ewing_dashboard")).status_code, 200)
        self.assertEqual(self.client.get(reverse("review_minute_sheet", args=[sheet.pk])).status_code, 200)
        response = self.client.post(reverse("review_minute_sheet", args=[sheet.pk]), {
            "decision": "approve", "decision_note": "Facilities and budget approved."
        })
        self.assertRedirects(response, reverse("ewing_dashboard"))
        sheet.refresh_from_db()
        event.refresh_from_db()
        self.assertEqual(sheet.status, ResourceRequest.Status.APPROVED)
        self.assertEqual(event.status, Event.Status.APPROVED)

    def test_hod_cannot_review_another_departments_event(self):
        other_hod_user = SocietyMember.objects.create_user(
            username="other-hod", password="Test-pass-123", role=SocietyMember.Role.HOD,
        )
        other_hod = HOD.objects.create(user=other_hod_user, name="Other HOD")
        other_department = Department.objects.create(name="Electrical Engineering", hod=other_hod)
        event = Event.objects.create(
            event_name="Private Department Event", description="Test", start_date=date.today() + timedelta(days=5),
            end_date=date.today() + timedelta(days=5), start_time=time(10), end_time=time(12),
            expected_number_attendees=50, venue=self.venue, department=other_department, organizer=self.member,
        )
        self.client.login(username="department-hod", password="Test-pass-123")
        response = self.client.get(reverse("review_event", args=[event.pk]))
        self.assertEqual(response.status_code, 404)

    def test_unauthenticated_user_cannot_open_dashboard(self):
        response = self.client.get(reverse("home"))
        self.assertRedirects(response, f"{reverse('login')}?next={reverse('home')}")

    def test_signup_creates_only_a_society_member(self):
        response = self.client.post(reverse("signup"), {
            "username": "new-member", "first_name": "New", "last_name": "Member",
            "email": "new@example.com", "department": self.department.pk,
            "password1": "Safe-Password-234!", "password2": "Safe-Password-234!",
        })
        self.assertRedirects(response, reverse("login"))
        created = SocietyMember.objects.get(username="new-member")
        self.assertEqual(created.role, SocietyMember.Role.SOCIETY_MEMBER)
        self.assertEqual(created.department, self.department)

    def test_signup_and_profile_pages_render_the_shared_portal_styles(self):
        signup_response = self.client.get(reverse("signup"))
        self.assertEqual(signup_response.status_code, 200)
        self.assertContains(signup_response, "portal.css")

        self.client.login(username="organizer", password="Test-pass-123")
        profile_response = self.client.get(reverse("profile"))
        self.assertEqual(profile_response.status_code, 200)
        self.assertContains(profile_response, "portal.css")

    def test_overlapping_venue_proposal_is_rejected(self):
        Event.objects.create(
            event_name="Existing Reservation", description="Already reserved",
            start_date=date.today() + timedelta(days=12), end_date=date.today() + timedelta(days=12),
            start_time=time(10), end_time=time(13), expected_number_attendees=80,
            venue=self.venue, department=self.department, organizer=self.member,
        )
        self.client.login(username="organizer", password="Test-pass-123")
        response = self.client.post(reverse("submit_event"), {
            "event_name": "Overlapping Proposal", "description": "Should be blocked",
            "start_date": (date.today() + timedelta(days=12)).isoformat(),
            "end_date": (date.today() + timedelta(days=12)).isoformat(),
            "start_time": "12:00", "end_time": "14:00",
            "expected_number_attendees": 50, "venue": self.venue.pk,
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Event.objects.filter(event_name="Overlapping Proposal").exists())
    def test_login_page_renders_username_and_password_fields(self):
        response = self.client.get(reverse("login"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="username"')
        self.assertContains(response, 'name="password"')

    def test_login_authenticates_registered_society_member(self):
        response = self.client.post(reverse("login"), {
            "username": "organizer", "password": "Test-pass-123",
        })

        # The login endpoint redirects to the role-aware dashboard router.
        # That router intentionally redirects Society Members to the member
        # home page, so assert the first redirect without asking
        # assertRedirects() to treat the router's second redirect as a page.
        self.assertRedirects(
            response, reverse("dashboard"), fetch_redirect_response=False
        )
        self.assertEqual(
            str(self.client.session.get("_auth_user_id")), str(self.member.pk)
        )

        dashboard_response = self.client.get(reverse("dashboard"))
        self.assertRedirects(dashboard_response, reverse("home"))
        self.assertEqual(self.client.get(reverse("home")).status_code, 200)

    def test_rejected_minute_sheet_does_not_reject_event(self):
        event = Event.objects.create(
            event_name="Approved Event", description="Still approved",
            start_date=date.today() + timedelta(days=5), end_date=date.today() + timedelta(days=5),
            start_time=time(10), end_time=time(12), expected_number_attendees=80,
            venue=self.venue, department=self.department, organizer=self.member,
            status=Event.Status.APPROVED,
        )
        sheet = ResourceRequest.objects.create(
            event=event, submitted_by=self.member, facilities_requested="Projector",
            budget_requested=Decimal("1000.00"),
        )
        self.client.login(username="ewing-reviewer", password="Test-pass-123")
        response = self.client.post(reverse("review_minute_sheet", args=[sheet.pk]), {
            "decision": "reject", "decision_note": "Insufficient justification.",
        })
        self.assertRedirects(response, reverse("ewing_dashboard"))
        sheet.refresh_from_db()
        event.refresh_from_db()
        self.assertEqual(sheet.status, ResourceRequest.Status.REJECTED)
        self.assertEqual(event.status, Event.Status.APPROVED)

    def test_society_member_cannot_open_hod_dashboard(self):
        self.client.login(username="organizer", password="Test-pass-123")
        response = self.client.get(reverse("hod_dashboard"))
        self.assertEqual(response.status_code, 403)

