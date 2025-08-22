# apps/training/migrations/0007_epic2_workout_rollups.py
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("training", "0004_alter_workout_date"),  # <-- replace with your last migration name
    ]

    operations = [
        migrations.AddField(
            model_name="workout",
            name="avg_hr",
            field=models.PositiveSmallIntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="workout",
            name="max_hr",
            field=models.PositiveSmallIntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="workout",
            name="avg_cadence",
            field=models.PositiveSmallIntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="workout",
            name="avg_power",
            field=models.PositiveSmallIntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="workout",
            name="distance",
            field=models.DecimalField(blank=True, decimal_places=2, max_digits=8, null=True),
        ),
        migrations.AddField(
            model_name="workout",
            name="source_sport",
            field=models.CharField(blank=True, max_length=64, null=True),
        ),
        migrations.AddField(
            model_name="workout",
            name="source_subtype",
            field=models.CharField(blank=True, max_length=64, null=True),
        ),
        migrations.AddField(
            model_name="workout",
            name="source_name",
            field=models.CharField(blank=True, max_length=128, null=True),
        ),
        migrations.AddField(
            model_name="workout",
            name="type_confidence",
            field=models.DecimalField(blank=True, decimal_places=2, max_digits=3, null=True),
        ),
        migrations.AddField(
            model_name="workout",
            name="type_locked",
            field=models.BooleanField(default=False),
        ),
    ]
