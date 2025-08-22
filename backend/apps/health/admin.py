# apps/health/admin.py
from django.contrib import admin
from .models import DailyCheckIn

@admin.register(DailyCheckIn)
class DailyCheckInAdmin(admin.ModelAdmin):
    list_display = ("user", "date", "sleep_hours", "resting_hr", "illness", "auto_source")
    list_filter = ("illness", "auto_source", "date")
    search_fields = ("user__username", "notes")
