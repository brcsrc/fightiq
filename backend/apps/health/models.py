from django.conf import settings
from django.db import models

class DailyCheckIn(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="checkins")
    date = models.DateField(db_index=True)

    # Core fields
    sleep_hours = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    sleep_quality = models.PositiveSmallIntegerField(null=True, blank=True)  # 1–5
    soreness = models.PositiveSmallIntegerField(null=True, blank=True)       # 1–5
    fatigue = models.PositiveSmallIntegerField(null=True, blank=True)        # 1–5
    stress = models.PositiveSmallIntegerField(null=True, blank=True)         # 1–5
    mood = models.PositiveSmallIntegerField(null=True, blank=True)           # 1–5
    resting_hr = models.PositiveSmallIntegerField(null=True, blank=True)
    rpe = models.PositiveSmallIntegerField(null=True, blank=True)            # 1–10
    illness = models.BooleanField(default=False)
    notes = models.TextField(blank=True, default="")
    auto_source = models.CharField(max_length=32, blank=True, default="")    

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = (("user", "date"),)
        ordering = ["-date"]

    def __str__(self):
        return f"{self.user} • {self.date}"
