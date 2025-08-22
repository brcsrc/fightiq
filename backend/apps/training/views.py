# apps/training/views.py

from urllib.parse import urlencode
import requests
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.signing import TimestampSigner, BadSignature, SignatureExpired
from django.shortcuts import redirect
from django.utils import timezone
from django.utils.dateparse import parse_datetime, parse_date
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator

from rest_framework import permissions, status, generics
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from datetime import datetime, timezone as dt_timezone, timedelta
from django.db.models import Sum

from .models import (
    Workout,
    StravaToken,
    StravaActivity,
    WorkoutType,
    AthleteZones,
    ActivityZoneDistribution,
    # --- Epic 3 models ---
    DailyTrainingLoad,
    RecoveryCheckin,
)
from .serializers import WorkoutSerializer, WorkoutMetricsSerializer, RecoveryCheckinSerializer

# ---------- WorkoutType mapper (normalize Strava -> FightIQ) ----------

MAP = {
    "Run": "Run",
    "Ride": "Strength & Conditioning",   # cycling as conditioning
    "Workout": "Padwork",                # default fallback for generic
}

KEYWORD_MAP = {
    "spar": "Sparring",
    "pad": "Padwork",
    "bag": "Bagwork",
    "shadow": "Shadowboxing",
    "jump": "Jump Rope",
    "rope": "Jump Rope",
    "clinch": "Clinching",
    "drill": "Drilling",
    "strength": "Strength & Conditioning",
    "cond": "Strength & Conditioning",
    "lift": "Strength & Conditioning",
    "gym": "Strength & Conditioning",
    "hiit": "Strength & Conditioning",
    "weight": "Strength & Conditioning",
}

def map_strava_to_fightiq(strava_sport, strava_name):
    """
    Normalize Strava/Garmin categories into FightIQ categories.
    - Keyword scan on activity name (highest priority)
    - Then direct sport_type mapping (except generic 'Workout')
    - Finally fall back to 'Workout'
    """
    lower_name = (strava_name or "").lower()
    for kw, mapped in KEYWORD_MAP.items():
        if kw in lower_name:
            return mapped

    if strava_sport and strava_sport != "Workout" and strava_sport in MAP:
        return MAP[strava_sport]

    return "Workout"


# --- Workouts ---

class WorkoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        qs = Workout.objects.filter(user=request.user).order_by("-date")
        return Response(WorkoutSerializer(qs, many=True).data, status=status.HTTP_200_OK)

    def post(self, request):
        data = request.data.copy()

        # Coerce workout_type to a valid FK id
        wt_in = data.get("workout_type", None)
        if wt_in in (None, "", []):
            return Response({"workout_type": ["This field is required."]},
                            status=status.HTTP_400_BAD_REQUEST)
        try:
            if isinstance(wt_in, int):
                wt_id = wt_in
                WorkoutType.objects.get(pk=wt_id)
            elif isinstance(wt_in, str) and wt_in.isdigit():
                wt_id = int(wt_in)
                WorkoutType.objects.get(pk=wt_id)
            else:
                wt_obj, _ = WorkoutType.objects.get_or_create(name=str(wt_in).strip())
                wt_id = wt_obj.id
            data["workout_type"] = wt_id
        except WorkoutType.DoesNotExist:
            return Response({"workout_type": ["Invalid workout_type."]},
                            status=status.HTTP_400_BAD_REQUEST)

        # If minutes by mistake, lift to seconds
        dur = data.get("duration")
        if isinstance(dur, (int, float)) and dur < 1000:
            data["duration"] = int(round(float(dur) * 60))
        elif isinstance(dur, str) and dur.isdigit():
            data["duration"] = int(dur)

        ser = WorkoutSerializer(data=data)
        if not ser.is_valid():
            return Response(ser.errors, status=status.HTTP_400_BAD_REQUEST)

        obj = ser.save(user=request.user)
        return Response(WorkoutSerializer(obj).data, status=status.HTTP_201_CREATED)


class WorkoutDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        try:
            workout = Workout.objects.get(pk=pk, user=request.user)
        except Workout.DoesNotExist:
            return Response({"error": "Workout not found"}, status=status.HTTP_404_NOT_FOUND)
        serializer = WorkoutSerializer(workout)
        return Response(serializer.data)


# --- Strava OAuth ---

signer = TimestampSigner()
User = get_user_model()


class StravaAuthorizeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        base = "https://www.strava.com/oauth/authorize"
        state = signer.sign(str(request.user.id))
        params = {
            "client_id": settings.STRAVA_CLIENT_ID,
            "response_type": "code",
            "redirect_uri": request.build_absolute_uri("/api/strava/callback/"),
            "approval_prompt": "force",
            "scope": "read,activity:read_all",
            "state": state,
        }
        authorize_url = f"{base}?{urlencode(params)}"
        return Response({"authorize_url": authorize_url})


class StravaCallbackView(APIView):
    """
    Handles Strava's redirect after user authorizes.
    Verifies `state`, exchanges `code` for tokens, and stores them in StravaToken.
    """
    permission_classes = [AllowAny]

    def get(self, request):
        code = request.query_params.get("code")
        state = request.query_params.get("state")

        if not code or not state:
            return Response({"error": "missing code/state"}, status=status.HTTP_400_BAD_REQUEST)

        # Verify state and extract user id
        try:
            user_id = int(signer.unsign(state, max_age=600))  # 10-minute validity window
        except (BadSignature, SignatureExpired, ValueError):
            return Response({"error": "invalid or expired state"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response({"error": "user not found"}, status=status.HTTP_404_NOT_FOUND)

        # Exchange authorization code for tokens
        resp = requests.post(
            "https://www.strava.com/oauth/token",
            data={
                "client_id": settings.STRAVA_CLIENT_ID,
                "client_secret": settings.STRAVA_CLIENT_SECRET,
                "code": code,
                "grant_type": "authorization_code",
            },
            timeout=15,
        )
        if resp.status_code != 200:
            return Response({"error": "token exchange failed", "detail": resp.text}, status=status.HTTP_400_BAD_REQUEST)

        data = resp.json()
        access_token = data.get("access_token")
        refresh_token = data.get("refresh_token")
        expires_at_unix = data.get("expires_at")

        athlete = data.get("athlete") or {}
        athlete_id = athlete.get("id")

        if not access_token:
            return Response({"error": "no access_token returned"}, status=status.HTTP_400_BAD_REQUEST)

        expires_at = (
            datetime.fromtimestamp(expires_at_unix, tz=dt_timezone.utc)
            if expires_at_unix
            else timezone.now()
        )

        # Save/update tokens for this user (includes athlete_id)
        StravaToken.objects.update_or_create(
            user=user,
            defaults={
                "access_token": access_token,
                "refresh_token": refresh_token,
                "expires_at": expires_at,
                "athlete_id": athlete_id,   
            },
        )

        frontend_url = getattr(settings, "FRONTEND_URL", "http://localhost:3000")
        return redirect(f"{frontend_url}/workouts?strava=connected")


def _get_valid_access_token(user):
    """Return a fresh access_token for user; refresh if expired."""
    try:
        st = StravaToken.objects.get(user=user)
    except StravaToken.DoesNotExist:
        return None, {"error": "Not connected to Strava. Authorize first."}

    now = timezone.now()
    if st.expires_at and st.expires_at <= now:
        # refresh
        resp = requests.post(
            "https://www.strava.com/oauth/token",
            data={
                "client_id": settings.STRAVA_CLIENT_ID,
                "client_secret": settings.STRAVA_CLIENT_SECRET,
                "grant_type": "refresh_token",
                "refresh_token": st.refresh_token,
            },
            timeout=15,
        )
        if resp.status_code != 200:
            return None, {"error": "Refresh failed", "detail": resp.text}

        data = resp.json()
        st.access_token = data.get("access_token") or st.access_token
        st.refresh_token = data.get("refresh_token") or st.refresh_token
        exp = data.get("expires_at")
        st.expires_at = (
            datetime.fromtimestamp(exp, tz=dt_timezone.utc) if exp else now
        )
        st.save()

    return st.access_token, None


# --- Shared importer for a single activity id (used by webhook + manual sync) ---

def _import_strava_activity_by_id(user, access_token, strava_activity_id: str):
    headers = {"Authorization": f"Bearer {access_token}"}

    # fetch detail every time
    r = requests.get(
        f"https://www.strava.com/api/v3/activities/{strava_activity_id}",
        headers=headers, timeout=15
    )
    if r.status_code != 200:
        return False, f"detail fetch {r.status_code}: {r.text[:120]}"
    det = r.json()

    # check if we already have it
    sa = StravaActivity.objects.filter(user=user, strava_id=str(strava_activity_id)).first()

    # common fields
    name = det.get("name") or ""
    type_name = det.get("sport_type") or det.get("type") or "Workout"
    duration = int(det.get("elapsed_time") or 0)
    distance_m = float(det.get("distance") or 0.0)
    calories = det.get("calories")
    polyline = (det.get("map") or {}).get("summary_polyline") or ""

    from django.utils.dateparse import parse_datetime
    dt_local = parse_datetime(det.get("start_date_local") or "")
    w_date = (dt_local.date() if dt_local else timezone.now().date())

    if not sa:
        # create new
        sa = StravaActivity.objects.create(
            user=user,
            strava_id=str(strava_activity_id),
            name=name,
            type=type_name,
            duration=duration,
            distance=distance_m,
            calories=int(calories) if isinstance(calories, (int, float)) else None,
            polyline=polyline,
        )
        # map type -> WorkoutType
        mapped = map_strava_to_fightiq(type_name, name)
        wt, _ = WorkoutType.objects.get_or_create(name=mapped)
        w = Workout.objects.create(
            user=user,
            workout_type=wt,
            duration=duration,
            calories=int(calories) if isinstance(calories, (int, float)) else None,
            notes=f"Synced from Strava: {name}",
            date=w_date,
            strava_activity=sa,
        )
        status_msg = "created"
    else:
        # update existing SA + linked workout if present
        sa.name = name
        sa.type = type_name
        sa.duration = duration
        sa.distance = distance_m
        sa.calories = int(calories) if isinstance(calories, (int, float)) else sa.calories
        sa.polyline = polyline
        sa.save()

        w = getattr(sa, "workout", None)
        if not w:
            mapped = map_strava_to_fightiq(type_name, name)
            wt, _ = WorkoutType.objects.get_or_create(name=mapped)
            w = Workout.objects.create(
                user=user, workout_type=wt, duration=duration, date=w_date, strava_activity=sa
            )
        else:
            # keep date in sync if Strava changed timezone/start time
            if w.date != w_date:
                w.date = w_date

        status_msg = "updated"

    # rollups
    w.distance = round(distance_m / 1000, 2)
    w.source_sport = type_name
    w.source_name = name
    to_update = ["distance", "source_sport", "source_name", "date"]

    # metrics
    avg_hr = det.get("average_heartrate")
    max_hr = det.get("max_heartrate")
    avg_cad = det.get("average_cadence")
    avg_watts = det.get("average_watts")
    cals_detail = det.get("calories")
    if avg_hr is not None: w.avg_hr = int(round(avg_hr)); to_update.append("avg_hr")
    if max_hr is not None: w.max_hr = int(round(max_hr)); to_update.append("max_hr")
    if avg_cad is not None: w.avg_cadence = int(round(avg_cad)); to_update.append("avg_cadence")
    if avg_watts is not None: w.avg_power = int(round(avg_watts)); to_update.append("avg_power")
    if isinstance(cals_detail, (int, float)): w.calories = int(round(cals_detail)); to_update.append("calories")
    w.duration = duration; to_update.append("duration")
    w.save(update_fields=list(set(to_update)))

    # zones
    zr = requests.get(
        f"https://www.strava.com/api/v3/activities/{strava_activity_id}/zones",
        headers=headers, timeout=15
    )
    if zr.status_code == 200:
        hr_distribution = {}
        for z in zr.json():
            if z.get("type") == "heartrate":
                for i, b in enumerate(z.get("distribution_buckets", []), start=1):
                    hr_distribution[f"z{i}"] = b.get("time", 0)
        if hr_distribution:
            ActivityZoneDistribution.objects.update_or_create(
                workout=w, defaults={"hr_distribution": hr_distribution}
            )

    return True, status_msg



# --- Webhook endpoint (verify + events) ---

@method_decorator(csrf_exempt, name="dispatch")
class StravaWebhookView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        # Verification handshake
        mode = request.query_params.get("hub.mode")
        token = request.query_params.get("hub.verify_token")
        challenge = request.query_params.get("hub.challenge")

        if mode == "subscribe" and token == getattr(settings, "STRAVA_VERIFY_TOKEN", ""):
            return Response({"hub.challenge": challenge}, status=200)
        return Response({"error": "verification failed"}, status=403)

    def post(self, request):
        body = request.data if isinstance(request.data, dict) else {}
        obj_type = body.get("object_type")   # 'activity'
        aspect = body.get("aspect_type")     # 'create' | 'update' | 'delete'
        owner_id = body.get("owner_id")      # athlete id
        activity_id = body.get("object_id")

        if obj_type != "activity" or aspect not in ("create", "update"):
            return Response({"ok": True})  # ignore other events

        # Resolve user via stored athlete_id
        st = StravaToken.objects.filter(athlete_id=owner_id).select_related("user").first()
        if not st:
            # Do not error webhook; just acknowledge
            return Response({"error": "unknown athlete"}, status=200)

        access_token, err = _get_valid_access_token(st.user)
        if not access_token:
            return Response({"error": "no token", "detail": err}, status=200)

        ok, msg = _import_strava_activity_by_id(st.user, access_token, str(activity_id))
        return Response({"ok": ok, "msg": msg}, status=200)


# --- Sync (manual) ---

class StravaSyncView(APIView):
    """
    Pull recent activities from Strava into per-user StravaActivity,
    and auto-create linked Workout rows (OneToOne) with basic rollups
    and per-activity heart-rate zone distributions.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        per_page = int(request.query_params.get("per_page", "50"))
        max_pages = int(request.query_params.get("max_pages", "1"))
        create_workouts = request.query_params.get("create_workouts", "true").lower() != "false"

        access_token, err = _get_valid_access_token(request.user)
        if not access_token:
            return Response(err, status=400)

        headers = {"Authorization": f"Bearer {access_token}"}

        # Keep athlete zones fresh if user has none yet (best-effort)
        if not AthleteZones.objects.filter(user=request.user).exists():
            try:
                fetch_and_store_athlete_zones(request.user, access_token)
            except Exception:
                pass

        created, skipped = 0, 0

        for page in range(1, max_pages + 1):
            r = requests.get(
                "https://www.strava.com/api/v3/athlete/activities",
                headers=headers,
                params={"per_page": per_page, "page": page},
                timeout=20,
            )
            if r.status_code != 200:
                return Response({"error": "Fetch failed", "detail": r.text}, status=400)

            batch = r.json()
            if not batch:
                break

            for a in batch:
                strava_id = str(a.get("id") or "")
                if not strava_id:
                    continue

                if StravaActivity.objects.filter(user=request.user, strava_id=strava_id).exists():
                    skipped += 1
                    continue

                name = a.get("name") or ""
                type_name = a.get("sport_type") or a.get("type") or "Workout"
                duration = int(a.get("elapsed_time") or 0)
                distance_m = float(a.get("distance") or 0.0)
                calories = a.get("calories")
                polyline = (a.get("map") or {}).get("summary_polyline") or ""

                sa = StravaActivity.objects.create(
                    user=request.user,
                    strava_id=strava_id,
                    name=name,
                    type=type_name,
                    duration=duration,
                    distance=distance_m,
                    calories=calories if isinstance(calories, int) else None,
                    polyline=polyline,
                )
                created += 1

                if not create_workouts:
                    continue

                dt_local = parse_datetime(a.get("start_date_local") or "")
                w_date = (dt_local.date() if dt_local else timezone.now().date())

                mapped = map_strava_to_fightiq(type_name, name)
                wt, _ = WorkoutType.objects.get_or_create(name=mapped)

                w = Workout.objects.create(
                    user=request.user,
                    workout_type=wt,
                    duration=duration,
                    calories=calories if isinstance(calories, int) else None,
                    notes=f"Synced from Strava: {name}",
                    date=w_date,
                    strava_activity=sa,
                )

                w.distance = round(distance_m / 1000, 2)
                w.source_sport = type_name
                w.source_name = name
                to_update = ["distance", "source_sport", "source_name"]

                dr = requests.get(
                    f"https://www.strava.com/api/v3/activities/{strava_id}",
                    headers=headers,
                    timeout=15,
                )
                if dr.status_code == 200:
                    det = dr.json()
                    avg_hr = det.get("average_heartrate")
                    max_hr = det.get("max_heartrate")
                    avg_cad = det.get("average_cadence")
                    avg_watts = det.get("average_watts")
                    cals_detail = det.get("calories")

                    if avg_hr is not None:
                        w.avg_hr = int(round(avg_hr)); to_update.append("avg_hr")
                    if max_hr is not None:
                        w.max_hr = int(round(max_hr)); to_update.append("max_hr")
                    if avg_cad is not None:
                        w.avg_cadence = int(round(avg_cad)); to_update.append("avg_cadence")
                    if avg_watts is not None:
                        w.avg_power = int(round(avg_watts)); to_update.append("avg_power")
                    if cals_detail is not None and isinstance(cals_detail, (int, float)):
                        w.calories = int(round(cals_detail)); to_update.append("calories")

                if to_update:
                    w.save(update_fields=to_update)

                zr = requests.get(
                    f"https://www.strava.com/api/v3/activities/{strava_id}/zones",
                    headers=headers,
                    timeout=15,
                )
                if zr.status_code == 200:
                    hr_distribution = {}
                    for z in zr.json():
                        if z.get("type") == "heartrate":
                            for i, b in enumerate(z.get("distribution_buckets", []), start=1):
                                hr_distribution[f"z{i}"] = b.get("time", 0)
                    if hr_distribution:
                        ActivityZoneDistribution.objects.update_or_create(
                            workout=w,
                            defaults={"hr_distribution": hr_distribution},
                        )

        return Response({"status": "ok", "created": created, "skipped_existing": skipped}, status=200)


# --- Strava Zones (HR / Power) ---

def fetch_and_store_athlete_zones(user, access_token):
    url = "https://www.strava.com/api/v3/athlete/zones"
    r = requests.get(url, headers={"Authorization": f"Bearer {access_token}"}, timeout=15)
    r.raise_for_status()
    data = r.json()
    AthleteZones.objects.update_or_create(
        user=user,
        defaults={
            "hr_zones": data.get("heart_rate", {}),
            "power_zones": data.get("power", {}),
        },
    )

class StravaZonesView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def get(self, request):
        access_token, err = _get_valid_access_token(request.user)
        if not access_token:
            return Response(err, status=400)
        fetch_and_store_athlete_zones(request.user, access_token)
        zones = AthleteZones.objects.get(user=request.user)
        return Response({"heart_rate": zones.hr_zones, "power": zones.power_zones}, status=200)


def fetch_activity_zones(access_token, strava_activity_id):
    url = f"https://www.strava.com/api/v3/activities/{strava_activity_id}/zones"
    r = requests.get(url, headers={"Authorization": f"Bearer {access_token}"}, timeout=15)
    if r.status_code != 200:
        return {}
    hr_distribution = {}
    for z in r.json():
        if z.get("type") == "heartrate":
            for i, b in enumerate(z.get("distribution_buckets", []), start=1):
                hr_distribution[f"z{i}"] = b.get("time", 0)
    return hr_distribution


class WorkoutMetricsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        try:
            w = Workout.objects.get(pk=pk, user=request.user)
        except Workout.DoesNotExist:
            return Response({"error": "Workout not found for user"}, status=404)

        dist = getattr(getattr(w, "zone_distribution", None), "hr_distribution", None) or {}
        hr_zones = {f"zone{i}": dist.get(f"z{i}", 0) for i in range(1, 6)}
        return Response({"hr_zones": hr_zones, "units": "sec"}, status=200)


# --- Streams (optional, for charts in UI) ---

class WorkoutStreamsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        types = request.query_params.get(
            "types", "heartrate,cadence,time,latlng"
        ).split(",")
        types = [t.strip() for t in types if t.strip()]

        try:
            w = Workout.objects.get(pk=pk, user=request.user)
        except Workout.DoesNotExist:
            return Response({"error": "Workout not found for user"}, status=404)
        if not w.strava_activity:
            return Response({"error": "No linked Strava activity"}, status=400)

        access_token, err = _get_valid_access_token(request.user)
        if not access_token:
            return Response(err, status=400)

        headers = {"Authorization": f"Bearer {access_token}"}
        url = f"https://www.strava.com/api/v3/activities/{w.strava_activity.strava_id}/streams"

        def _normalize(json_obj):
            out = {}
            keys = ("time", "heartrate", "cadence", "latlng")

            if isinstance(json_obj, dict):
                for k in keys:
                    blk = json_obj.get(k)
                    if isinstance(blk, dict) and isinstance(blk.get("data"), list):
                        out[k] = blk["data"]
            elif isinstance(json_obj, list):
                for item in json_obj:
                    k = item.get("type")
                    if k in keys:
                        data = item.get("data")
                        if isinstance(data, list):
                            out[k] = data
            return out

        base_params = {
            "keys": ",".join(types),
            "key_by_type": "true",
            "series_type": "time",
            "resolution": "high",
        }
        r = requests.get(url, headers=headers, params=base_params, timeout=20)
        if r.status_code == 200:
            out = _normalize(r.json())
            if out:
                return Response(out, status=200)

        alt_params = [("key_by_type", "true"), ("series_type", "time"), ("resolution", "high")]
        alt_params += [("keys[]", k) for k in types]
        r2 = requests.get(url, headers=headers, params=alt_params, timeout=20)
        if r2.status_code == 200:
            out = _normalize(r2.json())
            if out:
                return Response(out, status=200)

        return Response(
            {
                "error": "Stream fetch empty",
                "status1": r.status_code,
                "detail1": r.text[:500],
                "status2": r2.status_code,
                "detail2": r2.text[:500],
            },
            status=200,
        )


# --- Type override / lock (optional) ---

class WorkoutTypeUpdateView(APIView):
    """
    PATCH /api/workouts/<pk>/type/
    body: {"workout_type": "Padwork", "type_locked": true}
    """
    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request, pk):
        try:
            w = Workout.objects.get(pk=pk, user=request.user)
        except Workout.DoesNotExist:
            return Response({"error": "Workout not found"}, status=404)

        new_type = request.data.get("workout_type")
        lock = request.data.get("type_locked", None)

        updates = []
        if new_type:
            wt, _ = WorkoutType.objects.get_or_create(name=new_type)
            w.workout_type = wt
            updates.append("workout_type")
        if lock is not None:
            w.type_locked = bool(lock)
            updates.append("type_locked")

        if updates:
            w.save(update_fields=updates)
        return Response({"ok": True, "updated": updates}, status=200)


# ---------- Epic 3: Recovery engine ----------

ZONE_WEIGHTS = {"z1": 1.0, "z2": 2.0, "z3": 3.0, "z4": 5.0, "z5": 7.0}

def _daily_zone_weighted_load(user, date):
    workouts = Workout.objects.filter(user=user, date=date)
    total = 0.0
    for w in workouts:
        dist = getattr(getattr(w, "zone_distribution", None), "hr_distribution", None)
        if dist:
            minutes = 0.0
            for k, secs in dist.items():
                weight = ZONE_WEIGHTS.get(k, 1.0)
                minutes += (secs or 0) / 60.0 * weight
            total += minutes
        else:
            total += (w.duration or 0) / 60.0
    return round(total, 2)


def _recompute_daily_load(user, date):
    load = _daily_zone_weighted_load(user, date)
    dtl, _ = DailyTrainingLoad.objects.update_or_create(
        user=user, date=date, defaults={"load": load}
    )

    start_acute = date - timedelta(days=2)
    acute_sum = DailyTrainingLoad.objects.filter(
        user=user, date__gte=start_acute, date__lte=date
    ).aggregate(s=Sum("load"))["s"] or 0.0

    start_chronic = date - timedelta(days=6)
    chronic_qs = DailyTrainingLoad.objects.filter(
        user=user, date__gte=start_chronic, date__lte=date
    )
    chronic_sum = chronic_qs.aggregate(s=Sum("load"))["s"] or 0.0
    chronic_avg = chronic_sum / max(1, chronic_qs.count())

    dtl.acute_3d = round(acute_sum, 2)
    dtl.chronic_7d = round(chronic_avg, 2)
    dtl.save(update_fields=["acute_3d", "chronic_7d", "updated_at"])
    return dtl


def _score_from_ratio(acute, chronic):
    eps = 1e-6
    ratio = acute / max(chronic, eps)

    diff = abs(ratio - 1.0)
    if diff <= 0.2:
        base = 90 - diff * 50
    elif diff <= 0.4:
        base = 80 - (diff - 0.2) * 50
    elif diff <= 0.6:
        base = 70 - (diff - 0.4) * 75
    else:
        base = 55 - min(15, (diff - 0.6) * 100)

    return max(0, min(100, round(base, 1)))


def _modifier_from_checkin(checkin: RecoveryCheckin):
    if not checkin:
        return 0.0

    mod = 0.0
    mod += (checkin.sleep_quality - 3) * 3.0
    mod += (3 - checkin.soreness) * 2.0
    mod += (3 - checkin.fatigue) * 2.0
    mod += (3 - checkin.stress) * 2.0

    if checkin.resting_hr is not None:
        delta = checkin.resting_hr - 60
        mod += max(-8.0, min(8.0, -0.4 * delta))

    if checkin.illness:
        mod -= 12.0

    return mod


def _compute_recovery_score(user, date):
    dtl = _recompute_daily_load(user, date)
    base = _score_from_ratio(dtl.acute_3d, dtl.chronic_7d)

    checkin = RecoveryCheckin.objects.filter(user=user, date=date).first()
    mod = _modifier_from_checkin(checkin)

    score = max(0, min(100, round(base + mod)))
    return {
        "date": date.isoformat(),
        "score": score,
        "base": base,
        "modifier": round(mod, 1),
        "acute_3d": dtl.acute_3d,
        "chronic_7d": dtl.chronic_7d,
        "load": dtl.load,
    }


class RecoveryScoreView(APIView):
    """
    GET /api/recovery/score?date=YYYY-MM-DD (default today)
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        d = request.query_params.get("date")
        if d:
            target_date = parse_date(d)
        else:
            target_date = timezone.localdate()
        if not target_date:
            return Response({"error": "Invalid date"}, status=400)

        payload = _compute_recovery_score(request.user, target_date)
        return Response(payload, status=200)


class RecoveryTrendView(APIView):
    """
    GET /api/recovery/trend?range=28d  (returns last N days including today)
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        rng = request.query_params.get("range", "28d")
        try:
            days = int(rng.rstrip("d"))
        except Exception:
            days = 28
        days = max(1, min(90, days))

        today = timezone.localdate()
        out = []
        for i in range(days - 1, -1, -1):
            day = today - timedelta(days=i)
            out.append(_compute_recovery_score(request.user, day))

        return Response(out, status=200)


def _last_ndays(n: int):
    n = max(1, min(90, int(n)))
    today = timezone.localdate()
    for i in range(n - 1, -1, -1):
        yield today - timedelta(days=i)


class ZoneTrendView(APIView):
    """
    GET /api/recovery/zones/trend/?days=28
    Returns daily totals of time (minutes) spent in HR zones Z1..Z5, aggregated
    from ActivityZoneDistribution.hr_distribution for each workout day.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        days = request.query_params.get("days", "28")
        try:
            days = int(days)
        except Exception:
            days = 28
        days = max(1, min(90, days))

        out = []
        for d in _last_ndays(days):
            workouts = Workout.objects.filter(user=request.user, date=d)

            z = {"z1": 0.0, "z2": 0.0, "z3": 0.0, "z4": 0.0, "z5": 0.0}
            for w in workouts:
                dist = getattr(getattr(w, "zone_distribution", None), "hr_distribution", None)
                if not dist:
                    continue
                for i in range(1, 6):
                    secs = float(dist.get(f"z{i}", 0) or 0)
                    z[f"z{i}"] += secs / 60.0  # minutes

            total_min = sum(z.values())
            out.append({
                "date": d.isoformat(),
                "Z1": round(z["z1"], 2),
                "Z2": round(z["z2"], 2),
                "Z3": round(z["z3"], 2),
                "Z4": round(z["z4"], 2),
                "Z5": round(z["z5"], 2),
                "total_min": round(total_min, 2),
            })

        return Response(out, status=200)


# --- Dashboard summary helpers (Epic 4) ---

def _drivers_from_payload(payload, checkin):
    drivers = []

    ratio = (payload["acute_3d"] / max(1e-6, payload["chronic_7d"])) if payload["chronic_7d"] else 0.0
    if ratio > 1.4:
        drivers.append("High acute load")
    elif ratio < 0.6:
        drivers.append("Much lower than usual load")

    yday = (parse_date(payload["date"]) or timezone.localdate())
    yday -= timedelta(days=1)
    tz_minutes = 0.0
    try:
        workouts = Workout.objects.filter(user=checkin.user if checkin else None, date=yday) if checkin else Workout.objects.filter(user__pk=-1)
    except Exception:
        workouts = Workout.objects.none()
    z4_5 = 0.0
    for w in workouts:
        dist = getattr(getattr(w, "zone_distribution", None), "hr_distribution", None)
        if dist:
            for k, secs in dist.items():
                if k in ("z4", "z5"):
                    z4_5 += secs / 60.0
                tz_minutes += secs / 60.0
    if z4_5 >= 10:
        drivers.append("High Z4/Z5 yesterday")

    if checkin:
        if checkin.sleep_quality <= 2:
            drivers.append("Low sleep quality")
        if checkin.soreness >= 4:
            drivers.append("Soreness high")
        if checkin.fatigue >= 4:
            drivers.append("Fatigue high")
        if checkin.stress >= 4:
            drivers.append("Stress high")
        if checkin.resting_hr and checkin.resting_hr >= 65:
            drivers.append("Elevated resting HR")
        if checkin.illness:
            drivers.append("Illness reported")

    if not drivers and payload["score"] >= 80:
        drivers.append("Well recovered")
    elif not drivers:
        drivers.append("Balanced day")

    seen = set()
    out = []
    for d in drivers:
        if d not in seen:
            out.append(d); seen.add(d)
    return out[:4]


class DashboardSummaryView(APIView):
    """
    GET /api/dashboard/summary?date=YYYY-MM-DD (defaults to today)
    Returns: { score, base, modifier, acute_3d, chronic_7d, date, drivers:[], mini_trend:[{date,score,load}] }
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        d = request.query_params.get("date")
        target_date = parse_date(d) if d else timezone.localdate()
        if not target_date:
            return Response({"error": "Invalid date"}, status=400)

        payload = _compute_recovery_score(request.user, target_date)

        checkin = RecoveryCheckin.objects.filter(user=request.user, date=target_date).first()
        drivers = _drivers_from_payload(payload, checkin)

        mini = []
        for i in range(6, -1, -1):
            day = target_date - timedelta(days=i)
            p = _compute_recovery_score(request.user, day)
            mini.append({"date": p["date"], "score": p["score"], "load": p["load"]})

        return Response({**payload, "drivers": drivers, "mini_trend": mini}, status=200)


class RecoveryCheckinHistoryView(APIView):
    """
    GET /api/recovery/checkins?start=YYYY-MM-DD&end=YYYY-MM-DD
    Returns list of check-ins (inclusive) sorted by date asc.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        s = parse_date(request.query_params.get("start") or "")
        e = parse_date(request.query_params.get("end") or "")
        if not s or not e or s > e:
            return Response({"error": "Invalid start/end"}, status=400)

        qs = RecoveryCheckin.objects.filter(user=request.user, date__gte=s, date__lte=e).order_by("date")
        data = [{
            "date": c.date.isoformat(),
            "sleep_quality": c.sleep_quality,
            "soreness": c.soreness,
            "fatigue": c.fatigue,
            "stress": c.stress,
            "resting_hr": c.resting_hr,
            "illness": c.illness,
        } for c in qs]
        return Response(data, status=200)


class RecoveryCheckinUpsertView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        d = parse_date(request.query_params.get("date") or "")
        if not d:
            d = timezone.localdate()
        c = RecoveryCheckin.objects.filter(user=request.user, date=d).first()
        if not c:
            return Response({"exists": False, "date": d.isoformat()}, status=200)
        return Response({"exists": True, **RecoveryCheckinSerializer(c).data}, status=200)

    def post(self, request):
        payload = request.data.copy()
        if not payload.get("date"):
            payload["date"] = timezone.localdate().isoformat()
        obj, created = RecoveryCheckin.objects.update_or_create(
            user=request.user,
            date=parse_date(payload["date"]),
            defaults={k: payload.get(k) for k in
                      ["sleep_quality","soreness","fatigue","stress","resting_hr","illness"]},
        )
        return Response(RecoveryCheckinSerializer(obj).data, status=201 if created else 200)
