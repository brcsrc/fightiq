from datetime import timedelta
import random
from django.utils import timezone
from django.contrib.auth import get_user_model
from apps.training.models import RecoveryCheckin

USERNAME = "tymour"
DAYS = 30  # backfill last 30 days

u = get_user_model().objects.get(username=USERNAME)
today = timezone.localdate()
created = updated = 0

# baselines
BASE_SLEEP = 3.4
BASE_SORE  = 2.6
BASE_FAT   = 2.7
BASE_STR   = 2.5
BASE_RHR   = 60

def clamp15(x):
    return max(1, min(5, int(round(x))))

for i in range(1, DAYS + 1):
    d = today - timedelta(days=i)
    rough = random.random() < 0.18

    sleep    = clamp15(BASE_SLEEP + random.uniform(-1.2, 1.2) + (-1 if rough else 0))
    soreness = clamp15(BASE_SORE  + random.uniform(-1.0, 1.2) + ( 1 if rough else 0))
    fatigue  = clamp15(BASE_FAT   + random.uniform(-1.0, 1.2) + ( 1 if rough else 0))
    stress   = clamp15(BASE_STR   + random.uniform(-1.0, 1.2) + ( 1 if rough else 0))
    rhr      = int(round(BASE_RHR + random.uniform(-5, 6)      + ( 4 if rough else 0)))
    illness  = random.random() < (0.06 if not rough else 0.12)

    obj, was_created = RecoveryCheckin.objects.update_or_create(
        user=u, date=d,
        defaults=dict(
            sleep_quality=sleep,
            soreness=soreness,
            fatigue=fatigue,
            stress=stress,
            resting_hr=rhr,
            illness=illness,
        )
    )
    created += 1 if was_created else 0
    updated += 0 if was_created else 1

print(f"Done. created={created}, updated={updated}, user={u.username}")
