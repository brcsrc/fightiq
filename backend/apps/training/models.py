from django.db import models
from django.conf import settings
from django.utils import timezone


class WorkoutType(models.Model):
    name = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.name


class StravaActivity(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    strava_id = models.CharField(max_length=100)  # unique per user
    name = models.CharField(max_length=255)
    type = models.CharField(max_length=50)
    duration = models.IntegerField()
    distance = models.FloatField()
    calories = models.IntegerField(null=True, blank=True)
    polyline = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "strava_id"],
                name="uniq_strava_activity_per_user",
            ),
        ]
        indexes = [
            models.Index(fields=["user", "strava_id"]),
        ]

    def __str__(self):
        return f"{self.user.username} – {self.name}"


class Workout(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    workout_type = models.ForeignKey(WorkoutType, on_delete=models.CASCADE)
    duration = models.IntegerField()
    calories = models.IntegerField(null=True, blank=True)
    notes = models.TextField(null=True, blank=True)
    date = models.DateField(default=timezone.localdate)
    strava_activity = models.OneToOneField(
        StravaActivity, on_delete=models.SET_NULL, null=True, blank=True
    )

    # --- Epic 2 Rollup fields ---
    avg_hr = models.PositiveSmallIntegerField(null=True, blank=True)
    max_hr = models.PositiveSmallIntegerField(null=True, blank=True)
    avg_cadence = models.PositiveSmallIntegerField(null=True, blank=True)
    avg_power = models.PositiveSmallIntegerField(null=True, blank=True)
    distance = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    source_sport = models.CharField(max_length=64, null=True, blank=True)
    source_subtype = models.CharField(max_length=64, null=True, blank=True)
    source_name = models.CharField(max_length=128, null=True, blank=True)
    type_confidence = models.DecimalField(
        max_digits=3, decimal_places=2, null=True, blank=True
    )
    type_locked = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} – {self.workout_type.name} on {self.date}"


class AthleteZones(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="athlete_zones"
    )
    hr_zones = models.JSONField(default=dict)      
    power_zones = models.JSONField(default=dict, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"AthleteZones for {self.user.username}"


class ActivityZoneDistribution(models.Model):
    workout = models.OneToOneField(
        Workout, on_delete=models.CASCADE, related_name="zone_distribution"
    )
    hr_distribution = models.JSONField(default=dict)     
    power_distribution = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"ZoneDist for Workout {self.workout.id}"


class StravaToken(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="strava_token"
    )
    access_token = models.CharField(max_length=255)
    refresh_token = models.CharField(max_length=255)
    expires_at = models.DateTimeField()
    # NEW: who this token belongs to on Strava
    athlete_id = models.BigIntegerField(null=True, blank=True, db_index=True)

    def __str__(self):
        return f"Strava Token for {self.user.username}"



# --- Epic 3: Recovery ---

class RecoveryCheckin(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    date = models.DateField()
    # 1–5 Likert scales
    sleep_quality = models.PositiveSmallIntegerField(default=3)  # higher=better
    soreness = models.PositiveSmallIntegerField(default=3)       # higher=worse
    fatigue = models.PositiveSmallIntegerField(default=3)        # higher=worse
    stress = models.PositiveSmallIntegerField(default=3)         # higher=worse
    resting_hr = models.PositiveSmallIntegerField(null=True, blank=True)
    illness = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = (("user", "date"),)
        indexes = [models.Index(fields=["user", "date"])]

    def __str__(self):
        return f"RecoveryCheckin {self.user} {self.date}"


class DailyTrainingLoad(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    date = models.DateField()
    load = models.FloatField(default=0.0)       # zone-weighted minutes
    acute_3d = models.FloatField(default=0.0)   # rolling 3-day sum
    chronic_7d = models.FloatField(default=0.0) # rolling 7-day average

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = (("user", "date"),)
        indexes = [models.Index(fields=["user", "date"])]

    def __str__(self):
        return f"DailyLoad {self.user} {self.date}: {self.load}"
