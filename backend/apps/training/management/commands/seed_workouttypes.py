from django.core.management.base import BaseCommand
from apps.training.models import WorkoutType

class Command(BaseCommand):
    help = "Seed the WorkoutType table with default workout types"

    def handle(self, *args, **kwargs):
        # Every label the mapper can emit (plus fallback)
        workout_types = [
            "Run",
            "Strength & Conditioning",
            "Padwork",
            "Bagwork",
            "Shadowboxing",
            "Jump Rope",
            "Sparring",
            "Clinching",
            "Drilling",
            "Workout",  # fallback/catch-all
        ]

        for wt in workout_types:
            obj, created = WorkoutType.objects.get_or_create(name=wt)
            if created:
                self.stdout.write(self.style.SUCCESS(f"Added workout type: {wt}"))
            else:
                self.stdout.write(self.style.WARNING(f"Workout type already exists: {wt}"))
