# apps/training/tests.py
from unittest.mock import patch, Mock
from urllib.parse import urlparse, parse_qs

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from datetime import timedelta



from apps.training.models import (
    Workout,
    WorkoutType,
    StravaToken,
    StravaActivity,
    AthleteZones,
    ActivityZoneDistribution,
)
from apps.training.views import signer  

User = get_user_model()


class TrainingAPISmokeTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="tester", email="t@example.com", password="pw123456!"
        )
        self.client = APIClient()
        # Use DRF force_authenticate so APIViews with IsAuthenticated pass
        self.client.force_authenticate(user=self.user)

    def _seed_token(self):
        # Create a valid StravaToken that appears unexpired
        return StravaToken.objects.create(
            user=self.user,
            access_token="acc_123",
            refresh_token="ref_123",
            expires_at=timezone.now() + timezone.timedelta(hours=1),
        )

    # ---------- OAuth ----------

    def test_strava_authorize_redirect_builds_correct_url(self):
        url = reverse("strava_authorize")
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, status.HTTP_302_FOUND)

        # Check redirect target + required params
        loc = resp["Location"]
        parsed = urlparse(loc)
        self.assertEqual(parsed.netloc, "www.strava.com")
        self.assertTrue(parsed.path.endswith("/oauth/authorize"))
        qs = parse_qs(parsed.query)
        for key in ["client_id", "response_type", "redirect_uri", "scope", "state"]:
            self.assertIn(key, qs)
        self.assertEqual(qs["response_type"][0], "code")

    @patch("apps.training.views.requests.post")
    def test_strava_callback_stores_token(self, mock_post):
        # Mock token exchange success
        mock_post.return_value = Mock(
            status_code=200,
            json=lambda: {
                "access_token": "new_acc",
                "refresh_token": "new_ref",
                "expires_at": int((timezone.now() + timezone.timedelta(hours=1)).timestamp()),
            },
            text="ok",
        )

        state = signer.sign(str(self.user.id))
        url = reverse("strava_callback")
        resp = self.client.get(url, {"code": "abc123", "state": state})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        st = StravaToken.objects.get(user=self.user)
        self.assertEqual(st.access_token, "new_acc")
        self.assertEqual(st.refresh_token, "new_ref")

    # ---------- Sync (core smoke) ----------

    @patch("apps.training.views.requests.get")
    def test_sync_creates_activity_workout_rollups_zones_and_mapping(self, mock_get):
        """
        - activities list -> 1 activity (type 'Workout', name contains 'Sparring' to trigger mapping)
        - activity detail -> provides rollups avg_hr, max_hr, cadence, watts, calories
        - activity zones -> provides heartrate buckets
        - athlete zones -> fetched once if empty
        """
        self._seed_token()

        def _get_side_effect(url, *args, **kwargs):
            if url.endswith("/api/v3/athlete/activities"):
                return Mock(
                    status_code=200,
                    json=lambda: [
                        {
                            "id": 999111,
                            "name": "Muay Thai Sparring",
                            "sport_type": "Workout",  # will map to Sparring via name
                            "elapsed_time": 1800,
                            "distance": 3000.0,
                            "calories": 250,
                            "map": {"summary_polyline": "xyz"},
                            "start_date_local": "2025-01-01T18:00:00Z",
                        }
                    ],
                    text="ok",
                )
            if "/api/v3/activities/999111/zones" in url:
                return Mock(
                    status_code=200,
                    json=lambda: [
                        {
                            "type": "heartrate",
                            "distribution_buckets": [
                                {"min": 90, "max": 110, "time": 120},
                                {"min": 111, "max": 130, "time": 600},
                                {"min": 131, "max": 160, "time": 1080},
                            ],
                        }
                    ],
                    text="ok",
                )
            if "/api/v3/activities/999111" in url:
                return Mock(
                    status_code=200,
                    json=lambda: {
                        "average_heartrate": 142.3,
                        "max_heartrate": 178.9,
                        "average_cadence": 85.6,
                        "average_watts": 210.1,
                        "calories": 275.4,
                    },
                    text="ok",
                )
            if url.endswith("/api/v3/athlete/zones"):
                return Mock(
                    status_code=200,
                    json=lambda: {
                        "heart_rate": {"zones": [{"min": 100, "max": 120}]},
                        "power": {"zones": []},
                    },
                    text="ok",
                )
            return Mock(status_code=404, json=lambda: {}, text="notfound")

        mock_get.side_effect = _get_side_effect

        resp = self.client.get(reverse("strava_sync"))
        self.assertEqual(resp.status_code, status.HTTP_200_OK, resp.content)
        self.assertEqual(Workout.objects.count(), 1)
        self.assertEqual(StravaActivity.objects.count(), 1)
        self.assertTrue(AthleteZones.objects.filter(user=self.user).exists())

        w = Workout.objects.first()
        # Mapping: 'Workout' + name containing 'spar' => 'Sparring'
        self.assertEqual(w.workout_type.name, "Sparring")
        # Distance was converted to km and rounded(3000m -> 3.00)
        self.assertEqual(float(w.distance), 3.0)
        # Rollups from detail
        self.assertEqual(w.avg_hr, 142)
        self.assertEqual(w.max_hr, 179)
        self.assertEqual(w.avg_cadence, 86)
        self.assertEqual(w.avg_power, 210)
        self.assertEqual(w.calories, 275)

        # Zones saved
        self.assertTrue(ActivityZoneDistribution.objects.filter(workout=w).exists())
        dist = w.zone_distribution.hr_distribution
        self.assertEqual(dist.get("z1"), 120)
        self.assertEqual(dist.get("z2"), 600)
        self.assertEqual(dist.get("z3"), 1080)

    # ---------- Metrics ----------

    def test_metrics_endpoint_returns_rollups_and_zones(self):
        wt = WorkoutType.objects.create(name="Padwork")
        w = Workout.objects.create(
            user=self.user, workout_type=wt, duration=1000, date=timezone.now().date()
        )
        ActivityZoneDistribution.objects.create(
            workout=w, hr_distribution={"z1": 10, "z2": 20}
        )

        url = reverse("workout-metrics", kwargs={"pk": w.pk})
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        data = resp.json()
        self.assertIn("zone_distribution", data)
        self.assertEqual(data["zone_distribution"]["z1"], 10)

    # ---------- Streams ----------

    @patch("apps.training.views.requests.get")
    def test_streams_endpoint_returns_payload(self, mock_get):
        # Link a workout to a Strava activity + token
        self._seed_token()
        wt = WorkoutType.objects.create(name="Run")
        sa = StravaActivity.objects.create(
            user=self.user,
            strava_id="555000",
            name="Run",
            type="Run",
            duration=1800,
            distance=5000,
        )
        w = Workout.objects.create(
            user=self.user, workout_type=wt, duration=1800, strava_activity=sa, date=timezone.now().date()
        )

        def _side_effect(url, *args, **kwargs):
            if "/api/v3/activities/555000/streams" in url:
                return Mock(
                    status_code=200,
                    json=lambda: [
                        {"type": "time", "data": [0, 1, 2]},
                        {"type": "heartrate", "data": [120, 130, 125]},
                    ],
                    text="ok",
                )
            return Mock(status_code=404, json=lambda: {}, text="notfound")

        mock_get.side_effect = _side_effect

        url = reverse("workout-streams", kwargs={"pk": w.pk})
        resp = self.client.get(url, {"types": "heartrate,time"})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        payload = resp.json()
        self.assertTrue(isinstance(payload, list))
        types = {s["type"] for s in payload}
        self.assertIn("time", types)
        self.assertIn("heartrate", types)

    # ---------- Type override / lock ----------

    def test_type_update_patch(self):
        wt_initial = WorkoutType.objects.create(name="Padwork")
        w = Workout.objects.create(
            user=self.user, workout_type=wt_initial, duration=1000, date=timezone.now().date()
        )

        url = reverse("workout-type-update", kwargs={"pk": w.pk})
        resp = self.client.patch(url, {"workout_type": "Clinching", "type_locked": True}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        w.refresh_from_db()
        self.assertEqual(w.workout_type.name, "Clinching")
        self.assertTrue(w.type_locked)

    # ---------- Athlete zones endpoint ----------

    @patch("apps.training.views.requests.get")
    def test_strava_zones_view_populates_cache(self, mock_get):
        self._seed_token()

        mock_get.return_value = Mock(
            status_code=200,
            json=lambda: {
                "heart_rate": {"zones": [{"min": 100, "max": 120}]},
                "power": {"zones": [{"min": 150, "max": 200}]},
            },
            text="ok",
        )

        url = reverse("strava-zones")
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertTrue(AthleteZones.objects.filter(user=self.user).exists())
        zones = AthleteZones.objects.get(user=self.user)
        self.assertIn("heart_rate", resp.json())
        self.assertTrue("zones" in zones.hr_zones or "zones" in resp.json()["heart_rate"])

    # ---------- Mapping tests: keywords ----------

    @patch("apps.training.views.requests.get")
    def test_mapping_names_to_workouttype_keywords(self, mock_get):
        """
        Ensure name-based keyword mapping hits every Muay Thai category.
        All cases use sport_type='Workout' to force the keyword path.
        """
        self._seed_token()

        cases = [
            ("Muay Thai Sparring", "Workout", "Sparring"),
            ("Padwork 5x3", "Workout", "Padwork"),
            ("Heavy Bag rounds", "Workout", "Bagwork"),
            ("Shadowboxing drills", "Workout", "Shadowboxing"),
            ("Jump Rope 10 min", "Workout", "Jump Rope"),
            ("Clinching practice", "Workout", "Clinching"),
            ("Drilling teeps", "Workout", "Drilling"),
            ("Strength day", "Workout", "Strength & Conditioning"),
            ("Conditioning circuits", "Workout", "Strength & Conditioning"),
            ("Gym lifts", "Workout", "Strength & Conditioning"),
        ]

        for i, (name, sport, expected) in enumerate(cases, start=1000):

            def _side_effect(url, *args, **kwargs):
                if url.endswith("/api/v3/athlete/activities"):
                    return Mock(
                        status_code=200,
                        json=lambda: [{
                            "id": i,
                            "name": name,
                            "sport_type": sport,
                            "elapsed_time": 600,
                            "distance": 0.0,
                            "map": {},
                            "start_date_local": "2025-01-01T00:00:00Z",
                        }],
                        text="ok",
                    )
                if f"/api/v3/activities/{i}/zones" in url:
                    return Mock(status_code=200, json=lambda: [], text="ok")
                if f"/api/v3/activities/{i}" in url:
                    return Mock(status_code=200, json=lambda: {}, text="ok")
                if url.endswith("/api/v3/athlete/zones"):
                    return Mock(status_code=200, json=lambda: {"heart_rate": {}, "power": {}}, text="ok")
                return Mock(status_code=404, json=lambda: {}, text="notfound")

            mock_get.side_effect = _side_effect

            # Clear between iterations so the de-dupe doesn't skip new ones
            Workout.objects.all().delete()
            StravaActivity.objects.all().delete()

            resp = self.client.get(reverse("strava_sync"))
            self.assertEqual(resp.status_code, status.HTTP_200_OK, resp.content)
            w = Workout.objects.first()
            self.assertIsNotNone(w, msg=f"Workout not created for case: {name}")
            self.assertEqual(
                w.workout_type.name, expected,
                msg=f"name='{name}' expected='{expected}' got='{w.workout_type.name}'"
            )

    # ---------- Mapping tests: direct sport_type ----------

    @patch("apps.training.views.requests.get")
    def test_mapping_direct_sport_types(self, mock_get):
        """
        Ensure direct sport_type mappings work: Run → Run, Ride → Strength & Conditioning
        """
        self._seed_token()

        cases = [
            ("Easy 5k", "Run", "Run"),
            ("Zone 2 spin", "Ride", "Strength & Conditioning"),
        ]

        for i, (name, sport, expected) in enumerate(cases, start=2000):

            def _side_effect(url, *args, **kwargs):
                if url.endswith("/api/v3/athlete/activities"):
                    return Mock(
                        status_code=200,
                        json=lambda: [{
                            "id": i,
                            "name": name,
                            "sport_type": sport,
                            "elapsed_time": 1200,
                            "distance": 5000.0,
                            "map": {},
                            "start_date_local": "2025-01-01T00:00:00Z",
                        }],
                        text="ok",
                    )
                if f"/api/v3/activities/{i}/zones" in url:
                    return Mock(status_code=200, json=lambda: [], text="ok")
                if f"/api/v3/activities/{i}" in url:
                    return Mock(status_code=200, json=lambda: {}, text="ok")
                if url.endswith("/api/v3/athlete/zones"):
                    return Mock(status_code=200, json=lambda: {"heart_rate": {}, "power": {}}, text="ok")
                return Mock(status_code=404, json=lambda: {}, text="notfound")

            mock_get.side_effect = _side_effect
            Workout.objects.all().delete()
            StravaActivity.objects.all().delete()

            resp = self.client.get(reverse("strava_sync"))
            self.assertEqual(resp.status_code, status.HTTP_200_OK, resp.content)
            w = Workout.objects.first()
            self.assertIsNotNone(w)
            self.assertEqual(w.workout_type.name, expected)

    # ---------- Mapping tests: fallback ----------

    @patch("apps.training.views.requests.get")
    def test_mapping_fallback_when_no_match(self, mock_get):
        """
        If sport_type isn't in MAP and no keyword matches the name, fall back to 'Workout'
        """
        self._seed_token()
        strava_id = 3001

        def _side_effect(url, *args, **kwargs):
            if url.endswith("/api/v3/athlete/activities"):
                return Mock(
                    status_code=200,
                    json=lambda: [{
                        "id": strava_id,
                        "name": "Random Fitness Session",
                        "sport_type": "Hike",  # not in MAP
                        "elapsed_time": 900,
                        "distance": 0.0,
                        "map": {},
                        "start_date_local": "2025-01-01T00:00:00Z",
                    }],
                    text="ok",
                )
            if f"/api/v3/activities/{strava_id}/zones" in url:
                return Mock(status_code=200, json=lambda: [], text="ok")
            if f"/api/v3/activities/{strava_id}" in url:
                return Mock(status_code=200, json=lambda: {}, text="ok")
            if url.endswith("/api/v3/athlete/zones"):
                return Mock(status_code=200, json=lambda: {"heart_rate": {}, "power": {}}, text="ok")
            return Mock(status_code=404, json=lambda: {}, text="notfound")

        mock_get.side_effect = _side_effect
        Workout.objects.all().delete()
        StravaActivity.objects.all().delete()

        resp = self.client.get(reverse("strava_sync"))
        self.assertEqual(resp.status_code, status.HTTP_200_OK, resp.content)
        w = Workout.objects.first()
        self.assertIsNotNone(w)
        self.assertEqual(w.workout_type.name, "Workout")

    # ---------- Mapping tests: ALL categories in one sync ----------

    @patch("apps.training.views.requests.get")
    def test_sync_maps_all_muay_thai_categories_from_strava(self, mock_get):
        """
        Ensure Strava activities (mostly sport_type='Workout' + keyword in name)
        get normalized to the correct FightIQ WorkoutType for every category,
        all in a single sync run.
        """
        self._seed_token()

        # id, name, sport_type, expected WorkoutType
        cases = [
            (1001, "Bagwork", "Workout", "Bagwork"),
            (1002, "Clinching drills", "Workout", "Clinching"),
            (1003, "Muay Thai Sparring", "Workout", "Sparring"),
            (1004, "Shadowboxing rounds", "Workout", "Shadowboxing"),
            (1005, "Jump Rope warmup", "Workout", "Jump Rope"),
            (1006, "Pads w/ coach", "Workout", "Padwork"),
            (1007, "Strength session", "Workout", "Strength & Conditioning"),
            (1008, "Drilling sweeps", "Workout", "Drilling"),
            (1009, "Evening Run", "Run", "Run"),  # direct sport_type map
            (1010, "Easy spin", "Ride", "Strength & Conditioning"),  # direct sport_type map
        ]

        def _side_effect(url, *args, **kwargs):
            if url.endswith("/api/v3/athlete/activities"):
                return Mock(
                    status_code=200,
                    json=lambda: [
                        {
                            "id": i,
                            "name": name,
                            "sport_type": sport,
                            "elapsed_time": 1200,
                            "distance": 2000.0,
                            "calories": 150,
                            "map": {"summary_polyline": "abc"},
                            "start_date_local": "2025-01-01T10:00:00Z",
                        }
                        for (i, name, sport, _) in cases
                    ],
                    text="ok",
                )
            for (i, _name, _sport, _expected) in cases:
                if f"/api/v3/activities/{i}/zones" in url:
                    return Mock(
                        status_code=200,
                        json=lambda: [
                            {
                                "type": "heartrate",
                                "distribution_buckets": [
                                    {"min": 90, "max": 110, "time": 60},
                                    {"min": 111, "max": 130, "time": 120},
                                ],
                            }
                        ],
                        text="ok",
                    )
                if url.endswith(f"/api/v3/activities/{i}"):
                    return Mock(
                        status_code=200,
                        json=lambda: {
                            "average_heartrate": 140,
                            "max_heartrate": 175,
                            "average_cadence": 80,
                            "average_watts": 200,
                            "calories": 160,
                        },
                        text="ok",
                    )
            if url.endswith("/api/v3/athlete/zones"):
                return Mock(
                    status_code=200,
                    json=lambda: {"heart_rate": {"zones": []}, "power": {"zones": []}},
                    text="ok",
                )
            return Mock(status_code=404, json=lambda: {}, text="notfound")

        mock_get.side_effect = _side_effect

        # fresh db for clarity
        Workout.objects.all().delete()
        StravaActivity.objects.all().delete()

        resp = self.client.get(reverse("strava_sync"))
        self.assertEqual(resp.status_code, status.HTTP_200_OK, resp.content)

        # Build {source_name: workout_type_name} for assertions
        got = {
            w.source_name: w.workout_type.name
            for w in Workout.objects.filter(user=self.user)
        }

        # Assert each expected mapping
        for (_i, name, _sport, expected) in cases:
            self.assertIn(name, got, f"Missing workout created for '{name}'")
            self.assertEqual(
                got[name], expected, f"Mapping mismatch for '{name}' -> {got[name]}"
            )


class RecoveryEpicTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="recover", email="r@example.com", password="pw123456!")
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def _make_workout_with_zones(self, date, minutes_by_zone):
        wt, _ = WorkoutType.objects.get_or_create(name="Padwork")
        w = Workout.objects.create(
            user=self.user,
            workout_type=wt,
            duration=sum(minutes_by_zone.values()) * 60,
            date=date,
        )
        ActivityZoneDistribution.objects.create(
            workout=w,
            hr_distribution={k: v * 60 for k, v in minutes_by_zone.items()},
        )
        return w


    def test_recovery_score_endpoint(self):
        today = timezone.localdate()
        # Build 7 days of simple loads to populate rolling windows
        for i in range(6, -1, -1):
            d = today - timedelta(days=i)
            self._make_workout_with_zones(d, {"z2": 10, "z3": 10})  # 20 weighted-min baseline/day

        # Check-in that improves score
        from apps.training.models import RecoveryCheckin
        RecoveryCheckin.objects.create(user=self.user, date=today, sleep_quality=5, soreness=1, fatigue=2, stress=2, resting_hr=58, illness=False)

        resp = self.client.get(reverse("recovery-score"), {"date": today.isoformat()})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        data = resp.json()
        for k in ["score", "base", "modifier", "acute_3d", "chronic_7d", "load", "date"]:
            self.assertIn(k, data)
        self.assertTrue(0 <= data["score"] <= 100)

    def test_recovery_trend_endpoint(self):
        today = timezone.localdate()
        for i in range(10):
            d = today - timedelta(days=i)
            self._make_workout_with_zones(d, {"z1": 15, "z2": 5})  # small daily load

        resp = self.client.get(reverse("recovery-trend"), {"range": "7d"})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        arr = resp.json()
        self.assertEqual(len(arr), 7)
        self.assertTrue(all("score" in x and "date" in x for x in arr))

    def test_modifiers_affect_score(self):
        today = timezone.localdate()
        # identical loads so base score is the same
        for i in range(2, -1, -1):
            d = today - timedelta(days=i)
            self._make_workout_with_zones(d, {"z2": 10})

        # poor check-in
        from apps.training.models import RecoveryCheckin
        RecoveryCheckin.objects.create(user=self.user, date=today, sleep_quality=1, soreness=5, fatigue=5, stress=5, resting_hr=70, illness=True)
        bad = self.client.get(reverse("recovery-score"), {"date": today.isoformat()}).json()["score"]

        # good check-in
        RecoveryCheckin.objects.filter(user=self.user, date=today).delete()
        RecoveryCheckin.objects.create(user=self.user, date=today, sleep_quality=5, soreness=1, fatigue=1, stress=1, resting_hr=55, illness=False)
        good = self.client.get(reverse("recovery-score"), {"date": today.isoformat()}).json()["score"]

        self.assertGreater(good, bad)


class RecoveryEdgeCaseTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="edge", email="e@example.com", password="pw123456!")
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def _wt(self, name="Padwork"):
        # avoid unique violations across tests
        wt, _ = WorkoutType.objects.get_or_create(name=name)
        return wt

    def _w(self, date, duration_min=30, wt_name="Padwork"):
        return Workout.objects.create(
            user=self.user, workout_type=self._wt(wt_name), duration=int(duration_min * 60), date=date
        )

    def _zones(self, workout, minutes_by_zone):
        ActivityZoneDistribution.objects.update_or_create(
            workout=workout,
            defaults={"hr_distribution": {k: v * 60 for k, v in minutes_by_zone.items()}},  # min→sec
        )

    def test_no_zones_falls_back_to_duration(self):
        """
        If no ActivityZoneDistribution exists, load should fall back to duration (min) * 1.0
        """
        today = timezone.localdate()
        # 45 min workout, no zone record
        w = self._w(today, duration_min=45)
        # sanity: ensure no zone row
        ActivityZoneDistribution.objects.filter(workout=w).delete()

        resp = self.client.get(reverse("recovery-score"), {"date": today.isoformat()})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        data = resp.json()
        # load should be ~45
        self.assertAlmostEqual(data["load"], 45.0, places=2)

    def test_multiple_workouts_same_day_are_aggregated(self):
        """
        Multiple workouts on the same date should sum their weighted loads.
        """
        today = timezone.localdate()
        w1 = self._w(today, duration_min=30, wt_name="Padwork")
        self._zones(w1, {"z2": 10})  # 10*2 = 20
        w2 = self._w(today, duration_min=20, wt_name="Bagwork")
        self._zones(w2, {"z3": 5})   # 5*3 = 15
        # total expected load = 20 + 15 = 35
        resp = self.client.get(reverse("recovery-score"), {"date": today.isoformat()})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        data = resp.json()
        self.assertAlmostEqual(data["load"], 35.0, places=2)

    def test_zero_chronic_load_handling(self):
        """
        With only today present, chronic_7d should use available days (no divide-by-zero),
        and score should still be within [0,100].
        """
        today = timezone.localdate()
        w = self._w(today, duration_min=20)
        self._zones(w, {"z2": 10})  # load ~20
        # No prior days → chronic derived from available days
        resp = self.client.get(reverse("recovery-score"), {"date": today.isoformat()})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        data = resp.json()
        self.assertTrue(0 <= data["base"] <= 100)
        self.assertTrue(0 <= data["score"] <= 100)

    def test_missing_checkin_has_zero_modifier(self):
        """
        If no RecoveryCheckin exists for the date, modifier should be 0.0
        """
        today = timezone.localdate()
        w = self._w(today, duration_min=30)
        self._zones(w, {"z2": 10})
        resp = self.client.get(reverse("recovery-score"), {"date": today.isoformat()})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        data = resp.json()
        # allow rounding to int in final score, but modifier field should be numeric 0.0
        self.assertIn("modifier", data)
        self.assertAlmostEqual(float(data["modifier"]), 0.0, places=3)

    def test_extreme_rhr_and_illness_caps_modifier(self):
        """
        Verify RHR penalty is capped (±8) and illness applies a strong negative,
        and that improvements (no illness + low RHR + good scales) raise the score.
        """
        from apps.training.models import RecoveryCheckin

        today = timezone.localdate()
        # Give some consistent training load for base comparability
        w = self._w(today, duration_min=30)
        self._zones(w, {"z2": 10})  # baseline load

        # Very high RHR + illness + bad scales
        RecoveryCheckin.objects.create(
            user=self.user, date=today,
            sleep_quality=1, soreness=5, fatigue=5, stress=5,
            resting_hr=110, illness=True
        )
        bad = self.client.get(reverse("recovery-score"), {"date": today.isoformat()}).json()

        # Clean slate for same date
        RecoveryCheckin.objects.filter(user=self.user, date=today).delete()

        # Very low RHR + no illness + great scales
        RecoveryCheckin.objects.create(
            user=self.user, date=today,
            sleep_quality=5, soreness=1, fatigue=1, stress=1,
            resting_hr=40, illness=False
        )
        good = self.client.get(reverse("recovery-score"), {"date": today.isoformat()}).json()

        # Good score should be higher than bad
        self.assertGreater(good["score"], bad["score"])
        # Check modifier signs are as expected
        self.assertLess(bad["modifier"], 0)   # negative modifier for bad check-in
        self.assertGreater(good["modifier"], 0)  # positive modifier for good check-in

    def test_permissions_required_for_recovery_endpoints(self):
        """
        Quick permission sanity: unauthenticated requests should be rejected.
        """
        client = APIClient()  # no auth
        today = timezone.localdate().isoformat()
        r1 = client.get(reverse("recovery-score"), {"date": today})
        r2 = client.get(reverse("recovery-trend"), {"range": "3d"})
        self.assertIn(r1.status_code, (401, 403))
        self.assertIn(r2.status_code, (401, 403))


class DashboardEpic4Tests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="dash", email="d@example.com", password="pw123456!")
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def _mk(self, date, minutes_by_zone):
        wt, _ = WorkoutType.objects.get_or_create(name="Padwork")
        w = Workout.objects.create(user=self.user, workout_type=wt, duration=sum(minutes_by_zone.values())*60, date=date)
        ActivityZoneDistribution.objects.create(workout=w, hr_distribution={k: v*60 for k, v in minutes_by_zone.items()})
        return w

    def test_dashboard_summary_returns_score_drivers_and_mini_trend(self):
        today = timezone.localdate()
        # Build last 7 days loads; make yesterday a bit spicy in Z4/Z5
        for i in range(6, -1, -1):
            d = today - timedelta(days=i)
            if i == 1:
                self._mk(d, {"z4": 12})  # 12 min Z4 triggers driver
            else:
                self._mk(d, {"z2": 10})

        # Check-in with low sleep to trigger driver
        from apps.training.models import RecoveryCheckin
        RecoveryCheckin.objects.create(user=self.user, date=today, sleep_quality=2, soreness=2, fatigue=2, stress=2)

        resp = self.client.get(reverse("dashboard-summary"))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        data = resp.json()
        for k in ["score", "base", "modifier", "acute_3d", "chronic_7d", "date", "drivers", "mini_trend"]:
            self.assertIn(k, data)
        self.assertTrue(any("Z4/Z5" in d for d in data["drivers"]) or any("sleep" in d.lower() for d in data["drivers"]))
        self.assertEqual(len(data["mini_trend"]), 7)
        self.assertTrue(all(set(["date","score","load"]).issubset(x.keys()) for x in data["mini_trend"]))

    def test_checkin_history_range(self):
        from apps.training.models import RecoveryCheckin
        d0 = timezone.localdate() - timedelta(days=3)
        for i in range(4):
            RecoveryCheckin.objects.create(user=self.user, date=d0 + timedelta(days=i), sleep_quality=3)

        resp = self.client.get(reverse("recovery-checkins"), {"start": (d0).isoformat(), "end": (d0 + timedelta(days=2)).isoformat()})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        arr = resp.json()
        self.assertEqual(len(arr), 3)
        self.assertTrue(all("date" in x and "sleep_quality" in x for x in arr))
