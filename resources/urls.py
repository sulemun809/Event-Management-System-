from django.urls import path
from . import views

urlpatterns = [
    path("event/<int:event_id>/minute-sheet/new/", views.create_minute_sheet, name="create_minute_sheet"),
    path("ewing/", views.ewing_dashboard, name="ewing_dashboard"),
    path("ewing/minute-sheet/<int:pk>/", views.review_minute_sheet, name="review_minute_sheet"),
]
