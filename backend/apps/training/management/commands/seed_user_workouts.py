import math
import random
import uuid
from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.training.models import (
    Workout, WorkoutType, StravaActivity, ActivityZoneDistribution
)

DEFAULT_STRAVA_CHANCE = 0.6

# Google Encoded Polyline (minimal) — encodes list[(lat, lng)]
def _encode_signed(value):
    value = int(round(value))
    value = ~(value << 1) if value < 0 else (value << 1)
    chunks = []
    while value >= 0x20:
        chunks.append((0x20 | (value & 0x1f)) + 63)
        value >>= 5
    chunks.append(value + 63)
    return "".join(map(chr, chunks))

def encode_polyline(points):
    last_lat = 0
    last_lng = 0
    res = []
    for lat, lng in points:
        lat_e5 = int(round(lat * 1e5))
        lng_e5 = int(round(lng * 1e5))
        d_lat = lat_e5 - last_lat
        d_lng = lng_e5 - last_lng
        res.append(_encode_signed(d_lat))
        res.append(_encode_signed(d_lng))
        last_lat, last_lng = lat_e5, lng_e5
    return "".join(res)

def random_route(center=(37.7749, -122.4194), km=5.0, points=120):
    """
    Build a small wiggly loop around `center` ~km long and return (polyline, meters).
    This is fake data just for maps/visuals.
    """
    # very rough meters-per-degree at SF latitude
    m_per_deg_lat = 111_000
    m_per_deg_lng = 88_000

    total_m = max(1000, km * 1000.0)
    step_m = total_m / max(20, points)

    lat, lng = center
    path = []
    heading = random.uniform(0, 2*math.pi)

    for _ in range(points):
        # small heading jitter
        heading += random.uniform(-0.15, 0.15)
        step_lat = (math.cos(heading) * step_m) / m_per_deg_lat
        step_lng = (math.sin(heading) * step_m) / m_per_deg_lng
        lat += step_lat
        lng += step_lng
        path.append((lat, lng))

    return encode_polyline(path), int(total_m)

# Zone distribution profiles by type (weights → we’ll normalize to duration)
TYPE_ZONE_WEIGHTS = {
    "Run":                    (1, 3, 3, 1, 0.4),
    "Strength & Conditioning":(0.5, 2, 3, 2, 1.5),
    "Padwork":                (1, 2.5, 3, 2, 1),
    "Bagwork":                (1, 2, 3, 2, 1.5),
    "Shadowboxing":           (2.5, 3, 1.5, 0.5, 0.2),
    "Jump Rope":              (1, 3, 3, 1, 0.3),
    "Sparring":               (0.5, 1.5, 2, 3, 2),
    "Clinching":              (1.5, 2, 2.5, 1.5, 0.5),
    "Drilling":               (2.0, 3, 1.5, 0.5, 0.2),
    "Workout":                (1, 2, 3, 2, 1),
}

WORKOUT_TYPES = [
    "Run",
    "Strength & Conditioning",
    "Padwork",
    "Bagwork",
    "Shadowboxing",
    "Jump Rope",
    "Sparring",
    "Clinching",
    "Drilling",
    "Workout",
]

def random_minutes(tname):
    # 20–90 min; runs tend to be longer
    if tname == "Run":
        return random.randint(30, 80)
    if tname in ("Sparring", "Strength & Conditioning"):
        return random.randint(30, 75)
    return random.randint(20, 60)

def random_distance_km(tname, minutes):
    if tname == "Run":
        # ballpark 5–12km depending on minutes
        base = max(3.0, minutes * random.uniform(0.08, 0.14))
        return round(base, 2)
    if tname == "Jump Rope":
        return 0.0
    return 0.0  # others default to 0 km

def random_calories(tname, minutes):
    # rough ballparks
    mult = {
        "Run": 12,
        "Jump Rope": 11,
        "Sparring": 11,
        "Strength & Conditioning": 9,
        "Bagwork": 10,
        "Padwork": 9,
        "Clinching": 8,
        "Drilling": 7,
        "Shadowboxing": 6,
        "Workout": 7,
    }.get(tname, 7)
    val = int(minutes * mult * random.uniform(0.8, 1.2))
    return max(80, val)

def random_hr(tname):
    # average HR range per type
    low, high = {
        "Run": (130, 170),
        "Jump Rope": (120, 165),
        "Sparring": (135, 175),
        "Strength & Conditioning": (115, 165),
        "Bagwork": (120, 170),
        "Padwork": (115, 165),
        "Clinching": (110, 155),
        "Drilling": (105, 150),
        "Shadowboxing": (95, 140),
        "Workout": (105, 155),
    }.get(tname, (110, 160))
    avg = random.randint(low, high)
    mx  = random.randint(max(avg+5, low+10), high+10)
    return avg, mx

def zone_seconds_for_duration(tname, duration_sec):
    weights = TYPE_ZONE_WEIGHTS.get(tname, TYPE_ZONE_WEIGHTS["Workout"])
    rnd = [max(0.1, w * random.uniform(0.7, 1.3)) for w in weights]
    s = sum(rnd)
    alloc = [int(duration_sec * (w / s)) for w in rnd]
    # fix rounding drift
    diff = duration_sec - sum(alloc)
    if diff != 0:
        alloc[-1] += diff
    z1, z2, z3, z4, z5 = alloc
    return {"z1": z1, "z2": z2, "z3": z3, "z4": z4, "z5": z5}

class Command(BaseCommand):
    help = "Seed one workout per type for a given username, randomized dates, some with Strava polyline, with HR and calories."

    def add_arguments(self, parser):
        parser.add_argument("username", type=str, help="Username to seed (e.g., 'tymour').")
        parser.add_argument("--days", type=int, default=40, help="Randomize within the last N days (default 40).")
        parser.add_argument("--strava-chance", type=float, default=DEFAULT_STRAVA_CHANCE,
                            help="Probability [0..1] a workout gets fake Strava polyline (default 0.6).")
        parser.add_argument("--dry-run", action="store_true", help="Print actions but do not write to DB.")

    def handle(self, *args, **opts):
        username = opts["username"]
        days = max(1, min(120, opts["days"]))
        strava_chance = max(0.0, min(1.0, opts["strava_chance"]))
        dry = opts["dry_run"]

        User = get_user_model()
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            raise CommandError(f"User '{username}' not found.")

        self.stdout.write(self.style.NOTICE(f"Seeding workouts for {username} …"))

        # ensure WorkoutType rows exist
        type_objs = {}
        for name in WORKOUT_TYPES:
            wt, _ = WorkoutType.objects.get_or_create(name=name)
            type_objs[name] = wt

        created = 0
        affected_dates = set()

        for tname in WORKOUT_TYPES:
            wt = type_objs[tname]
            # random date in the past N days
            day_offset = random.randint(0, days - 1)
            w_date = timezone.localdate() - timedelta(days=day_offset)

            minutes = random_minutes(tname)
            duration = minutes * 60
            dist_km = random_distance_km(tname, minutes)
            calories = random_calories(tname, minutes)
            avg_hr, max_hr = random_hr(tname)
            src_name = f"{tname} – seed"

            with_strava = (random.random() < strava_chance) and tname in ("Run", "Sparring", "Clinching", "Bagwork", "Padwork")

            # Optional fake route
            sa = None
            if with_strava:
                km_for_route = dist_km if dist_km > 0 else random.uniform(2.5, 7.0)
                poly, meters = random_route(km=km_for_route)
                sa_payload = {
                    "user": user,
                    "strava_id": f"seed-{uuid.uuid4().hex[:10]}",
                    "name": src_name,
                    "type": tname,
                    "duration": duration,
                    "distance": float(meters),
                    "calories": calories,
                    "polyline": poly,
                }
                if not dry:
                    sa = StravaActivity.objects.create(**sa_payload)

            w_payload = {
                "user": user,
                "workout_type": wt,
                "duration": duration,
                "calories": calories,
                "notes": "Seeded sample",
                "date": w_date,
                "avg_hr": avg_hr,
                "max_hr": max_hr,
                "distance": round(dist_km, 2) if dist_km else None,
                "source_sport": tname,
                "source_name": src_name,
            }
            if sa:
                w_payload["strava_activity"] = sa

            if dry:
                self.stdout.write(f"DRY-RUN: would create Workout({tname}) on {w_date} • {minutes}min, "
                                  f"{dist_km}km, {calories}kcal, HR {avg_hr}/{max_hr}, "
                                  f"{'with polyline' if sa else 'no polyline'}")
                continue

            w = Workout.objects.create(**w_payload)

            # Time-in-zone that sums to duration
            dist = zone_seconds_for_duration(tname, duration)
            ActivityZoneDistribution.objects.update_or_create(
                workout=w, defaults={"hr_distribution": dist}
            )

            created += 1
            affected_dates.add(w_date)

        self.stdout.write(self.style.SUCCESS(f"Created {created} workouts for {username}."))
        if created and not dry:
            self.stdout.write(self.style.NOTICE(
                "Done. Recovery/zone charts will pick these up automatically (ZoneTrendView aggregates "
                "ActivityZoneDistribution and the recovery views recompute loads on read)."
            ))
