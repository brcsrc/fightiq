from django.contrib import admin
from .models import WorkoutType, Workout, StravaActivity, StravaToken

@admin.register(WorkoutType)
class WorkoutTypeAdmin(admin.ModelAdmin):
    list_display = ("id", "name")
    search_fields = ("name",)

@admin.register(Workout)
class WorkoutAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "workout_type", "date", "duration", "strava_activity")
    list_filter = ("workout_type", "date")
    search_fields = ("user__username", "notes")

@admin.register(StravaActivity)
class StravaActivityAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "strava_id", "name", "type", "distance", "duration", "updated_at")
    list_filter = ("type",)
    search_fields = ("user__username", "name", "strava_id")

@admin.register(StravaToken)
class StravaTokenAdmin(admin.ModelAdmin):
    list_display = ("user", "expires_at")
    search_fields = ("user__username",)
