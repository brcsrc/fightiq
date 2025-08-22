# apps/training/migrations/0007_epic3_recovery.py
from django.db import migrations, models
import django.db.models.deletion
from django.conf import settings


class Migration(migrations.Migration):

    dependencies = [
        ("training", "0006_activityzonedistribution_athletezones"),  # <-- adjust to your latest migration
    ]

    operations = [
        migrations.CreateModel(
            name="RecoveryCheckin",
            fields=[
                ("id", models.AutoField(primary_key=True, serialize=False, auto_created=True, verbose_name="ID")),
                ("date", models.DateField()),
                ("sleep_quality", models.PositiveSmallIntegerField(default=3)),  # 1-5 (higher=better)
                ("soreness", models.PositiveSmallIntegerField(default=3)),       # 1-5 (higher=worse)
                ("fatigue", models.PositiveSmallIntegerField(default=3)),        # 1-5 (higher=worse)
                ("stress", models.PositiveSmallIntegerField(default=3)),         # 1-5 (higher=worse)
                ("resting_hr", models.PositiveSmallIntegerField(null=True, blank=True)),
                ("illness", models.BooleanField(default=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "unique_together": {("user", "date")},
                "indexes": [models.Index(fields=["user", "date"], name="recovery_checkin_user_date_idx")],
            },
        ),
        migrations.CreateModel(
            name="DailyTrainingLoad",
            fields=[
                ("id", models.AutoField(primary_key=True, serialize=False, auto_created=True, verbose_name="ID")),
                ("date", models.DateField()),
                ("load", models.FloatField(default=0.0)),
                ("acute_3d", models.FloatField(default=0.0)),
                ("chronic_7d", models.FloatField(default=0.0)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "unique_together": {("user", "date")},
                "indexes": [models.Index(fields=["user", "date"], name="daily_load_user_date_idx")],
            },
        ),
    ]
