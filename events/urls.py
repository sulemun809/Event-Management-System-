from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("my-events/", views.my_events, name="my_events"),
    path("events/submit/", views.submit_event, name="submit_event"),
    path("events/<int:pk>/", views.event_detail, name="event_detail"),
    path("events/<int:pk>/apply/", views.apply_to_event, name="apply_to_event"),
    path("events/<int:pk>/team/", views.manage_team, name="manage_team"),
    path("events/<int:pk>/change-request/", views.request_event_change, name="request_event_change"),
    path("hod/", views.hod_dashboard, name="hod_dashboard"),
    path("hod/events/<int:pk>/review/", views.review_event, name="review_event"),
    path("hod/changes/<int:pk>/review/", views.review_change_request, name="review_change_request"),
]
