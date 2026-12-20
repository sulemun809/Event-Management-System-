from datetime import time, timedelta
from decimal import Decimal
import os

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from accounts.models import Department, EwingMember, HOD, SocietyMember
from events.models import Event, EventMembership, Venue
from resources.models import ResourceRequest


class Command(BaseCommand):
    help = "Create local demonstration accounts, departments, venues, and sample workflow records."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("seed_demo is available only when DJANGO_DEBUG is enabled.")
        password = os.environ.get("DEMO_PASSWORD", "").strip()
        if not password:
            raise CommandError("Set DEMO_PASSWORD to a local-only value before running seed_demo.")
        departments_data = [
            ("Electrical Engineering", "hod_ee", "HOD - Electrical Engineering"),
            ("Information Security", "hod_is", "HOD - Information Security"),
            ("Software Engineering", "hod_se", "HOD - Software Engineering"),
        ]
        departments = {}
        for department_name, username, full_name in departments_data:
            user, created = SocietyMember.objects.get_or_create(
                username=username,
                defaults={"first_name": full_name, "role": SocietyMember.Role.HOD, "is_active": True},
            )
            if not created:
                user.role = SocietyMember.Role.HOD
            user.set_password(password)
            user.save()
            hod, _ = HOD.objects.get_or_create(user=user, defaults={"name": full_name})
            department, _ = Department.objects.get_or_create(name=department_name, defaults={"hod": hod})
            departments[department_name] = department

        ewing_user, created = SocietyMember.objects.get_or_create(
            username="ewing_demo",
            defaults={"first_name": "E-Wing", "last_name": "Reviewer", "role": SocietyMember.Role.EWING},
        )
        if not created:
            ewing_user.role = SocietyMember.Role.EWING
        ewing_user.set_password(password)
        ewing_user.save()
        EwingMember.objects.get_or_create(user=ewing_user, defaults={"display_name": "E-Wing Reviewer"})

        members = {}
        for suffix, department_name in [("ee", "Electrical Engineering"), ("is", "Information Security"), ("se", "Software Engineering")]:
            username = f"member_{suffix}"
            member, created = SocietyMember.objects.get_or_create(
                username=username,
                defaults={
                    "first_name": "Demo", "last_name": f"Member {suffix.upper()}",
                    "email": f"{username}@example.test", "role": SocietyMember.Role.SOCIETY_MEMBER,
                    "department": departments[department_name],
                },
            )
            if not created:
                member.role = SocietyMember.Role.SOCIETY_MEMBER
                member.department = departments[department_name]
            member.set_password(password)
            member.save()
            members[suffix] = member

        venues_data = [
            ("Main Auditorium", 500, "Central Block"),
            ("Seminar Hall", 150, "Academic Block"),
            ("Innovation Lab", 80, "Engineering Block"),
        ]
        venues = {}
        for name, capacity, building in venues_data:
            venue, _ = Venue.objects.get_or_create(
                venue_name=name, defaults={"capacity": capacity, "building": building, "is_active": True}
            )
            venues[name] = venue

        today = timezone.localdate()
        member = members["se"]
        department = departments["Software Engineering"]
        pending_event, _ = Event.objects.get_or_create(
            event_name="Demo Software Showcase Proposal",
            defaults={
                "description": "A sample proposal waiting for the Software Engineering HOD to review it.",
                "start_date": today + timedelta(days=35), "end_date": today + timedelta(days=35),
                "start_time": time(10, 0), "end_time": time(13, 0),
                "expected_number_attendees": 60, "venue": venues["Innovation Lab"],
                "department": department, "organizer": member, "status": Event.Status.PENDING,
            },
        )
        EventMembership.objects.get_or_create(
            event=pending_event, member=member, defaults={"role": EventMembership.Role.ORGANIZER}
        )

        approved_event, _ = Event.objects.get_or_create(
            event_name="Demo Approved Tech Talk",
            defaults={
                "description": "A sample approved event. Its pending Minute Sheet is visible in the E-Wing dashboard.",
                "start_date": today + timedelta(days=45), "end_date": today + timedelta(days=45),
                "start_time": time(14, 0), "end_time": time(16, 0),
                "expected_number_attendees": 100, "venue": venues["Seminar Hall"],
                "department": department, "organizer": member, "status": Event.Status.APPROVED,
                "reviewed_by": departments["Software Engineering"].hod.user,
                "reviewed_at": timezone.now(), "hod_note": "Approved demo record.",
            },
        )
        EventMembership.objects.get_or_create(
            event=approved_event, member=member, defaults={"role": EventMembership.Role.ORGANIZER}
        )
        ResourceRequest.objects.get_or_create(
            event=approved_event, submitted_by=member,
            defaults={
                "facilities_requested": "Projector, two microphones, and 100 chairs.",
                "budget_requested": Decimal("15000.00"),
                "justification": "Sample Minute Sheet for demonstrating the E-Wing approval workflow.",
                "status": ResourceRequest.Status.PENDING,
            },
        )

        self.stdout.write(self.style.SUCCESS("Demo data is ready."))
        self.stdout.write("The configured DEMO_PASSWORD was applied to demo accounts.")
        self.stdout.write("Society Members: member_ee, member_is, member_se")
        self.stdout.write("HOD accounts: hod_ee, hod_is, hod_se")
        self.stdout.write("E-Wing account: ewing_demo")
        self.stdout.write("Create your system administrator separately with: python manage.py createsuperuser")
