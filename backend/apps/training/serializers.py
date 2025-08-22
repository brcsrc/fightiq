# apps/training/serializers.py
from rest_framework import serializers
from .models import Workout, WorkoutType, DailyTrainingLoad, RecoveryCheckin

class WorkoutSerializer(serializers.ModelSerializer):
    # make FK writable (accepts numeric id)
    workout_type = serializers.PrimaryKeyRelatedField(
        queryset=WorkoutType.objects.all()
    )
    map = serializers.SerializerMethodField()
    # Optional: Decimal -> float
    distance = serializers.FloatField(required=False, allow_null=True)

    class Meta:
        model = Workout
        fields = "__all__"
        read_only_fields = ["user", "created_at", "updated_at"]

    def to_representation(self, instance):
        """Return nested {id,name} on read while keeping PK input on write."""
        data = super().to_representation(instance)
        wt = getattr(instance, "workout_type", None)
        data["workout_type"] = {"id": wt.id, "name": wt.name} if wt else None
        # keep existing map helper
        poly = getattr(getattr(instance, "strava_activity", None), "polyline", "")
        data["map"] = {"polyline": poly} if poly else None
        return data

    def get_map(self, obj):
        # not used because we overwrite above, but safe to keep
        poly = getattr(getattr(obj, "strava_activity", None), "polyline", "")
        return {"polyline": poly} if poly else None


class WorkoutMetricsSerializer(serializers.ModelSerializer):
    zone_distribution = serializers.SerializerMethodField()
    class Meta:
        model = Workout
        fields = (
            "id","avg_hr","max_hr","avg_cadence","avg_power",
            "calories","distance","zone_distribution"
        )
    def get_zone_distribution(self, obj):
        return getattr(getattr(obj, "zone_distribution", None), "hr_distribution", {})

class DailyTrainingLoadSerializer(serializers.ModelSerializer):
    class Meta:
        model = DailyTrainingLoad
        fields = ("date", "load", "acute_3d", "chronic_7d")

class RecoveryCheckinSerializer(serializers.ModelSerializer):
    class Meta:
        model = RecoveryCheckin
        fields = ("date","sleep_quality","soreness","fatigue","stress","resting_hr","illness")
