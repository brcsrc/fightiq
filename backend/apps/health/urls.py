from django.urls import path
from .views import CheckInListCreateView, CheckInDetailView

urlpatterns = [
    path("checkins/", CheckInListCreateView.as_view(), name="checkin-list-create"),
    path("checkins/<int:pk>/", CheckInDetailView.as_view(), name="checkin-detail"),
]
