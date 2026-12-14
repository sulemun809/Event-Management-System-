from datetime import date, time, timedelta

from django.test import TestCase
from django.urls import reverse

from accounts.models import Department, HOD, SocietyMember
from events.models import Event, TeamMembershipRequest, Venue


class EventAccessAndTeamTests(TestCase):
    def setUp(self):
        self.hod_user = SocietyMember.objects.create_user(
            username="qa-hod", password="Test-pass-123", role=SocietyMember.Role.HOD,
        )
        hod = HOD.objects.create(user=self.hod_user, name="QA HOD")
        self.department = Department.objects.create(name="QA Department", hod=hod)
        self.organizer = SocietyMember.objects.create_user(
            username="qa-organizer", password="Test-pass-123",
            role=SocietyMember.Role.SOCIETY_MEMBER, department=self.department,
        )
        self.venue = Venue.objects.create(
            venue_name="QA Hall", capacity=200, building="QA Block",
        )

    def make_event(self, *, status=Event.Status.PENDING, name="QA Event"):
        day = date.today() + timedelta(days=20)
        return Event.objects.create(
            event_name=name, description="QA fixture", start_date=day, end_date=day,
            start_time=time(10), end_time=time(12), expected_number_attendees=50,
            venue=self.venue, department=self.department, organizer=self.organizer,
            status=status,
        )

    def test_same_department_member_cannot_view_another_organizers_pending_event(self):
        colleague = SocietyMember.objects.create_user(
            username="qa-colleague", password="Test-pass-123",
            role=SocietyMember.Role.SOCIETY_MEMBER, department=self.department,
        )
        event = self.make_event()
        self.client.login(username=colleague.username, password="Test-pass-123")
        response = self.client.get(reverse("event_detail", args=[event.pk]))
        self.assertEqual(response.status_code, 404)

    def test_organizer_can_view_own_pending_event(self):
        event = self.make_event()
        self.client.login(username="qa-organizer", password="Test-pass-123")
        response = self.client.get(reverse("event_detail", args=[event.pk]))
        self.assertEqual(response.status_code, 200)

    def test_team_management_rejects_invalid_decision_without_changing_request(self):
        event = self.make_event(status=Event.Status.APPROVED, name="Approved QA Event")
        applicant = SocietyMember.objects.create_user(
            username="qa-applicant", password="Test-pass-123",
            role=SocietyMember.Role.SOCIETY_MEMBER, department=self.department,
        )
        team_request = TeamMembershipRequest.objects.create(event=event, member=applicant)
        self.client.login(username="qa-organizer", password="Test-pass-123")
        response = self.client.post(reverse("manage_team", args=[event.pk]), {
            "request_id": team_request.pk, "decision": "maybe",
        })
        self.assertRedirects(response, reverse("manage_team", args=[event.pk]))
        team_request.refresh_from_db()
        self.assertEqual(team_request.status, TeamMembershipRequest.Status.PENDING)
