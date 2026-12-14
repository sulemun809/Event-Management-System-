from django.conf import settings


def portal_flags(request):
    return {
        "event_submission_open": getattr(settings, "EVENT_SUBMISSION_OPEN", True),
    }
