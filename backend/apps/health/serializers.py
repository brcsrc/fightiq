from rest_framework import serializers
from .models import DailyCheckIn

class DailyCheckInSerializer(serializers.ModelSerializer):
    class Meta:
        model = DailyCheckIn
        read_only_fields = ("id", "created_at", "updated_at", "user", "auto_source")
        fields = (
            "id", "date",
            "sleep_hours", "sleep_quality", "soreness", "fatigue", "stress", "mood",
            "resting_hr", "rpe", "illness", "notes", "auto_source",
            "created_at", "updated_at",
        )

    def create(self, validated_data):
        validated_data["user"] = self.context["request"].user
        # Upsert by (user, date): edit if exists; else create
        obj, _created = DailyCheckIn.objects.update_or_create(
            user=validated_data["user"],
            date=validated_data["date"],
            defaults=validated_data,
        )
        return obj
