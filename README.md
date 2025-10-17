# 🥊 FightIQ — Muay Thai Training & Recovery Tracker

> Track fight-camp work, visualize routes/HR, and get a daily recovery signal.  
> Full‑stack: **Django REST + PostgreSQL** backend, **Next.js + Tailwind** frontend, with **Strava** and **Google Maps** integration, plus an **AI Coach** powered by OpenAI.

---

## 🎥 Demo Video

[![Watch the Demo](https://img.youtube.com/vi/m7iVjK8REGs/0.jpg)](https://www.youtube.com/watch?v=m7iVjK8REGs)

---

## 🔎 What the project does

- **Sync & log workouts**
  - OAuth connects to **Strava**; activities and zones are imported and de‑duplicated.
  - Add **manual** workouts from the UI; edit or filter by type/date/text.
- **Visualize effort**
  - **Time‑in‑Zone** bars (Z1–Z5) and **HR/Cadence** lines.
  - **Routes** rendered on **Google Maps**, with segments colored by HR zones.
- **Recovery & load**
  - Daily **zone‑weighted load** + **Acute (3‑day)** and **Chronic (7‑day)** windows.
  - A single **Recovery Score** (0–100) = base from acute/chronic ratio + modifiers from check‑ins.
- **Daily Check‑ins**
  - Sleep quality, soreness, fatigue, stress, resting HR, illness; upserted per day.
- **Coach Chat**
  - A category‑tagged, ASCII‑clean **AI coach** for drills, programming tips, and cautions.

---

## 🧱 Tech stack 

### Backend
- **Django 5.2** + **Django REST Framework**
- **PostgreSQL**
- **Auth:** DRF **TokenAuthentication** (default permissions: **IsAuthenticated**)
- **CORS:** `django-cors-headers` (allowed origins driven by `FRONTEND_URL`)
- **Integrations:** Strava (OAuth, webhooks, streams, zones), OpenAI (coach)
- **Env loading:** `python-dotenv` (`config/.env`)

### Frontend
- **Next.js 15**, **React 19**
- **Tailwind CSS v4**
- **@tanstack/react-query** (data fetching/caching)
- **Recharts** (charts)
- **Google Maps** via `@react-google-maps/api`
- **Mapbox polyline** (decoding fallback)
- **Zod + react-hook-form** (forms/validation)

---

## 🗂️ Main features mapped to code

### 1) Strava OAuth, token refresh, and de‑duplication
- **Where:** `apps/training/views.py`
  - `StravaAuthorizeView` → builds consent URL.
  - `StravaCallbackView` → exchanges `code` → saves tokens + `athlete_id` to `StravaToken`.
  - `_get_valid_access_token` → refreshes when `expires_at <= now`.
  - `StravaWebhookView` → verifies subscription and imports by **activity id** for `create/update` events.
  - `StravaSyncView` → paginates recent activities; **skips** existing by `(user, strava_id)`.
- **Models:** `StravaToken` (access/refresh/`expires_at`/`athlete_id`), `StravaActivity` (composite unique on `(user, strava_id)`), `Workout` (1‑1 with `StravaActivity`).
- **Result:** Deduped, idempotent imports; tokens auto‑refresh in the background.

### 2) Route + HR visualization
- **Stored polyline:** `StravaActivity.polyline`.
- **Frontend map:** `src/components/maps/RouteMap.tsx`
  - Uses Google Maps; prefers **latlng streams**, falls back to **encoded polyline**.
  - Colors segments by **HR zones** (Z1–Z5) with optional smoothing and short‑segment merging.
- **Workout detail page:** `app/workouts/[id]/page.tsx`
  - Shows **Time‑in‑Zone** bars, **Route**, and **HR/Cadence** lines.

### 3) Recovery engine (load, ACWR‑style base, modifiers)
- **Where:** `apps/training/views.py` — “Epic 3” section
  - `DailyTrainingLoad` stores: `load`, `acute_3d` (3‑day **sum**), `chronic_7d` (7‑day **average**).
  - `_daily_zone_weighted_load` computes zone‑weighted minutes using `ActivityZoneDistribution.hr_distribution`.
  - `_score_from_ratio` and `_modifier_from_checkin` → final **Recovery Score** with drivers.
  - Endpoints: `RecoveryScoreView`, `RecoveryTrendView`, `ZoneTrendView`, `DashboardSummaryView`.
- **Check‑ins:** `RecoveryCheckin` model + upsert endpoint (`RecoveryCheckinUpsertView`).

### 4) Coach chat
- **Where:** `apps/coach/*`
  - `ask_coach(...)` uses OpenAI with a strict ASCII prompt and **category rubric**.
  - `Conversation` + `ChatLog` models; short history is sent for context.
  - Pages: `/coach` with conversation list, delete, and streaming placeholder route.

---

## 🧩 Frontend structure (key pages)

- `/` — Marketing/landing (hero, features, how‑it‑works).
- `/login`, `/signup` — Auth forms (react‑hook‑form + zod).
- `/dashboard` — Recovery card + yesterday zone mix + recent workouts.
- `/workouts` — List + filters (type/date/text), **Sync Strava**, **Add Manual**.
- `/workouts/new` — Manual workout create (minutes → seconds conversion).
- `/workouts/[id]` — Detail with charts, route, streams.
- `/recovery` — Trend line, stacked zone area, summary.
- `/checkins` — Today form + 60‑day history with inline edit.
- `/coach` — AI coach with conversations.
- `/settings` — Profile + password update.

---

## 🧠 Problems faced → Solutions (from this codebase)

1) **Token lifecycle & background refresh**  
   - *Problem:* Strava tokens expire, causing failed calls.  
   - *Solution:* Store `access_token`, `refresh_token`, and `expires_at`. Before calling Strava, `_get_valid_access_token` refreshes if expired.  
   - *Code:* `apps/training/views.py` (`_get_valid_access_token`, `StravaCallbackView`).

2) **Duplicate imports during sync**  
   - *Problem:* Re‑syncing created duplicates.  
   - *Solution:* Model‑level **unique constraint** on `(user, strava_id)` and existence checks; “update or create” logic when importing details/zones.  
   - *Code:* `apps/training/models.py` (`StravaActivity` constraint), `StravaSyncView` / `_import_strava_activity_by_id`.

3) **Polyline/stream reliability**  
   - *Problem:* Encoded polyline vs. precise `latlng` streams.  
   - *Solution:* Store **encoded polyline** as fallback; prefer **streams** if present. Robust decoding and colored segments by HR zones.  
   - *Code:* `StravaActivity.polyline`, `RouteMap.tsx`.

4) **Simple, explainable recovery metric**  
   - *Problem:* Represent readiness with minimal magic.  
   - *Solution:* **Zone‑weighted minutes** → daily load; **acute/chronic** windows to build a base; modify with daily check‑ins (sleep/soreness/fatigue/stress/RHR/illness).  
   - *Code:* “Epic 3” helpers + views in `apps/training/views.py`.

5) **CORS/dev ergonomics**  
   - *Problem:* Cross‑origin requests between Next (3000) and Django (8000).  
   - *Solution:* `CORS_ALLOWED_ORIGINS` from `FRONTEND_URL` (and `127.0.0.1` variant), `CorsMiddleware` first.  
   - *Code:* `config/settings.py`.

6) **Consistent types on the wire**  
   - *Problem:* DRF serializes `DecimalField` as string; nested FKs vs numeric IDs.  
   - *Solution:* Serializer returns nested `{id,name}` on read while accepting **PK id** on write; `distance` coerced to float.  
   - *Code:* `WorkoutSerializer` in `apps/training/serializers.py`.

---

## 🏛️ Data model (high‑level)
- **StravaToken**(1–1 user): `access_token`, `refresh_token`, `expires_at`, `athlete_id`
- **StravaActivity**(N–1 user): `strava_id`, `name`, `type`, `duration`, `distance`, `calories`, `polyline`  
  ↳ **Workout**(1–1 StravaActivity): `workout_type`, `duration`, `distance`, `avg_hr`, `avg_cadence`, `avg_power`, `date`, `source_*`  
  ↳ **ActivityZoneDistribution**(1–1 Workout): `{hr_distribution}` (Z1–Z5 sec)
- **AthleteZones**(1–1 user): `hr_zones`, `power_zones`
- **RecoveryCheckin**(N–1 user): per‑day well‑being fields
- **DailyTrainingLoad**(N–1 user): `load`, `acute_3d`, `chronic_7d`
- **Coach:** `Conversation`, `ChatLog`

---

## 📐 System Architecture & Schema

This visual overview shows FightIQ’s full-stack design — including the **database schema**, **class structure**, and **user flow** from login to analytics.

[![FightIQ Architecture and ER Diagram](./Personal%20Project.png)](https://www.tldraw.com/f/gMivjrMCJxXHr3T97tMDY?d=v-4337.-2260.12401.6390.P4OwfbG2IqIayjvPeRtv6)


**Includes:**
- **ER Diagram (top right):** Core entities — `User`, `Workout`, `StravaActivity`, `WorkoutType`, `Checkin`, `RecoveryScore`, and `ChatLog` — and their relationships.  
- **Wireframe (bottom):** Frontend flow from Login → Dashboard → Workout logging → AI Coach → Recovery visualization.  
- **Model Spec (left):** Core backend classes and data fields defined in Django ORM.

---

## ✍️ Lessons learned
- **Idempotent sync** comes from model constraints + existence checks, not just code paths.
- Keeping **token refresh** centralized eliminates a class of 401/403 edge‑cases.
- A small, transparent **recovery formula** is better for trust than opaque “scores.”
- **Serializer design** (read shape vs write shape) makes the UI much simpler.
- Building **map + streams** rendering with graceful fallbacks avoids brittle UX.

---

## 👤 Author
**Tymour Aidabole** — Former U.S. Army Ranger • B.A. Computer Science, Columbia University  
LinkedIn: https://www.linkedin.com/in/tymour-aidabole-1284b0159/

GitHub: https://github.com/tymourknots
