# apps/training/urls.py
from django.urls import path
from django.urls import path, re_path
from .views import (
    WorkoutView, WorkoutDetailView,
    StravaAuthorizeView, StravaCallbackView, StravaSyncView, StravaZonesView,
    WorkoutMetricsView, WorkoutStreamsView, WorkoutTypeUpdateView, RecoveryScoreView, RecoveryTrendView,
    DashboardSummaryView, RecoveryCheckinHistoryView, RecoveryCheckinUpsertView, ZoneTrendView, StravaWebhookView
)

urlpatterns = [
    path('workouts/', WorkoutView.as_view(), name='workout-list-create'),
    path('workouts/<int:pk>/', WorkoutDetailView.as_view(), name='workout-detail'),

    # tolerate with/without trailing slash
    re_path(r"^workouts/(?P<pk>\d+)/metrics/?$", WorkoutMetricsView.as_view(), name="workout-metrics"),
    re_path(r"^workouts/(?P<pk>\d+)/streams/?$", WorkoutStreamsView.as_view(), name="workout-streams"),

    path("workouts/<int:pk>/type/", WorkoutTypeUpdateView.as_view(), name="workout-type-update"),
    path("strava/authorize/", StravaAuthorizeView.as_view(), name="strava_authorize"),
    path("strava/callback/", StravaCallbackView.as_view(), name="strava_callback"),
    path("strava/sync/", StravaSyncView.as_view(), name="strava_sync"),
    path("strava/zones/", StravaZonesView.as_view(), name="strava-zones"),
    path("strava/webhook/", StravaWebhookView.as_view()),  # <— NEW
    path("recovery/score/", RecoveryScoreView.as_view(), name="recovery-score"),
    path("recovery/trend/", RecoveryTrendView.as_view(), name="recovery-trend"),
    path("dashboard/summary/", DashboardSummaryView.as_view(), name="dashboard-summary"),
    path("recovery/checkins/", RecoveryCheckinHistoryView.as_view(), name="recovery-checkins"),
    path("recovery/checkin/", RecoveryCheckinUpsertView.as_view(), name="recovery-checkin"),
    path("recovery/zones/trend/", ZoneTrendView.as_view(), name="zone-trend"),
]
