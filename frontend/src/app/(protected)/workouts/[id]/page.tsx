"use client";

import Protected from "@/hooks/Protected";
import TopNav from "@/components/common/TopNav";
import { Card } from "@/components/ui/card";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import api from "@/lib/api";
import HeartRateLine from "@/components/charts/HeartRateLine";
import TimeInZoneBar from "@/components/charts/TimeInZoneBar";
import RouteMap from "@/components/maps/RouteMap";
import { iconForType } from "@/components/workouts/typeIcons";
import PrajioudDivider from "@/components/common/PrajioudDivider";
import RingCard from "@/components/common/RingCard";

// ---- Types ----
type WorkoutDetail = {
  id: number;
  date: string;
  duration: number;
  calories?: number | null;
  distance?: number | string | null;
  avg_hr?: number | null;
  max_hr?: number | null;
  avg_cadence?: number | null;
  avg_power?: number | null;
  source_name?: string | null;
  source_sport?: string | null; // <-- include for run detection
  workout_type: number | { id: number; name: string };
  map?: { polyline?: string } | null;
};

const TYPE_LABELS: Record<number, string> = {
  1: "Run",
  2: "Padwork",
  3: "Clinching",
  4: "Workout",
  5: "Strength & Conditioning",
  6: "Bagwork",
  7: "Shadowboxing",
  8: "Jump Rope",
  9: "Sparring",
  10: "Drilling",
};

const tnameOf = (w?: WorkoutDetail) =>
  !w
    ? ""
    : typeof w.workout_type === "object"
    ? w.workout_type.name
    : TYPE_LABELS[w.workout_type] ?? `Type #${w.workout_type}`;

const toMinutes = (sec?: number | null) => Math.round((sec ?? 0) / 60);
const toKm = (d?: number | string | null) =>
  typeof d === "string" ? parseFloat(d) : d ?? 0;
const mean = (arr?: number[]) =>
  arr && arr.length ? Math.round(arr.reduce((a, b) => a + b, 0) / arr.length) : undefined;

// Streams
function useWorkoutStreams(id?: string) {
  const url = id ? `/workouts/${id}/streams/` : "";
  const params = { types: "heartrate,cadence,time,latlng" };
  return useQuery({
    queryKey: ["workout-streams", id],
    queryFn: async () => {
      const r = await api.get(url, { params });
      return r.data as {
        heartrate?: number[];
        cadence?: number[];
        time?: number[];
        latlng?: Array<[number, number]>;
      };
    },
    enabled: !!id,
  });
}

// Metrics
function useWorkoutMetrics(id?: string) {
  const url = id ? `/workouts/${id}/metrics/` : "";
  return useQuery({
    queryKey: ["workout-metrics", id],
    queryFn: async () =>
      (await api.get(url)).data as {
        hr_zones?: Record<string, number>;
        units?: "sec" | "min";
      },
    enabled: !!id,
  });
}

function zonesToBars(
  zones?: Record<string, number>,
  units: "sec" | "min" = "sec"
): { zone: string; minutes: number }[] {
  if (!zones) return [];
  const toMin = (v: number) => (units === "sec" ? v / 60 : v);

  const keyHas = (k: string) => k in zones;
  const hasNumericNames = ["zone1", "zone2", "zone3", "zone4", "zone5"].every(keyHas);
  const hasShort = ["z1", "z2", "z3", "z4", "z5"].every(keyHas);

  const entries = hasNumericNames
    ? (["zone1", "zone2", "zone3", "zone4", "zone5"] as const).map((k) => [k, zones[k]] as const)
    : hasShort
    ? (["z1", "z2", "z3", "z4", "z5"] as const).map((k) => [k, zones[k]] as const)
    : Object.entries(zones);

  return entries.map(([k, v]) => ({
    zone: k.replace(/^zone/i, "Z").toUpperCase(),
    minutes: Number(toMin(v).toFixed(1)),
  }));
}

export default function WorkoutDetailPage() {
  const params = useParams<{ id: string }>();
  const id = params?.id as string | undefined;

  const { data: w, isLoading } = useQuery({
    queryKey: ["workout", id],
    queryFn: async () => (await api.get<WorkoutDetail>(`/workouts/${id}/`)).data,
    enabled: !!id,
  });

  const { data: streams } = useWorkoutStreams(id);
  const { data: metrics } = useWorkoutMetrics(id);
  const tiz = metrics?.hr_zones ? zonesToBars(metrics.hr_zones, metrics.units ?? "sec") : [];

  const titleType = tnameOf(w);
  const displayTitle = (w?.source_name || "").trim() || titleType || "Workout";
  const Icon = iconForType(titleType);

  // --- Derived flags & multipliers ---
  const isRun =
    (titleType && titleType.toLowerCase() === "run") ||
    (w?.source_sport && w.source_sport.toLowerCase() === "run");
  const cadenceMult = isRun ? 2 : 1;

  // --- Header summary values ---
  const durMin = toMinutes(w?.duration);
  const distKm = toKm(w?.distance);
  const avgHr = w?.avg_hr ?? mean(streams?.heartrate);
  const maxHr = w?.max_hr;

  const avgCadRaw = w?.avg_cadence ?? mean(streams?.cadence);
  const avgCad =
    typeof avgCadRaw === "number" ? Math.round(avgCadRaw * cadenceMult) : undefined;

  const totalTizMin = tiz.length ? Math.round(tiz.reduce((s, z) => s + z.minutes, 0)) : 0;

  return (
    <Protected>
      <TopNav />
      <main className="container mx-auto p-4 space-y-4">
        {isLoading && <Card className="h-28 p-4 animate-pulse" />}

        {w && (
          <>
            {/* Header Summary */}
            <RingCard>
              <Card className="p-5">
                <div className="flex items-start justify-between gap-4">
                  <div className="flex items-center gap-3">
                    <Icon className="h-6 w-6 opacity-90" />
                    <div>
                      <h1 className="text-xl font-semibold">
                        {displayTitle}
                        {titleType ? ` • ${titleType}` : ""}
                      </h1>
                      <div className="mt-1 text-sm opacity-80">
                        {w.date} · {durMin} min
                        {distKm ? ` · ${distKm.toFixed(1)} km` : ""}
                        {w.calories ? ` · ${w.calories} kcal` : ""}
                      </div>
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {avgHr ? (
                      <span className="rounded-xl border border-white/10 bg-white/5 px-2 py-1 text-xs">
                        Avg HR {avgHr} bpm
                      </span>
                    ) : null}
                    {maxHr ? (
                      <span className="rounded-xl border border-white/10 bg-white/5 px-2 py-1 text-xs">
                        Max HR {maxHr} bpm
                      </span>
                    ) : null}
                    {avgCad ? (
                      <span className="rounded-xl border border-white/10 bg-white/5 px-2 py-1 text-xs">
                        Avg Cadence {avgCad} spm
                      </span>
                    ) : null}
                    {w?.avg_power ? (
                      <span className="rounded-xl border border-white/10 bg-white/5 px-2 py-1 text-xs">
                        Avg Power {w.avg_power} W
                      </span>
                    ) : null}
                  </div>
                </div>
              </Card>
            </RingCard>

            {/* Charts Row */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              <RingCard>
                <Card className="p-4">
                  <div className="mb-2">
                    <h2 className="font-medium">Time in Zone</h2>
                    <PrajioudDivider className="mt-1 mb-3" />
                  </div>
                  <TimeInZoneBar data={tiz} />
                  <div className="mt-3 text-sm opacity-70">Total: {totalTizMin} min</div>
                </Card>
              </RingCard>

              <RingCard>
                <Card className="p-4">
                  <div className="mb-2">
                    <h2 className="font-medium">Route</h2>
                    <PrajioudDivider className="mt-1 mb-3" />
                  </div>
                  {w.map?.polyline || streams?.latlng ? (
                    <RouteMap
                      polyline={w.map?.polyline}
                      latlng={streams?.latlng}
                      heartrate={streams?.heartrate}
                      time={streams?.time}
                      hrZones={{ z2: 120, z3: 140, z4: 160, z5: 175 }}
                      minSegmentSec={8}
                      smoothWindow={5}
                    />
                  ) : (
                    <div className="text-sm opacity-70">No route available for this workout.</div>
                  )}
                </Card>
              </RingCard>
            </div>

            <RingCard>
              <Card className="p-4">
                <div className="mb-2">
                  <h2 className="font-medium">Heart Rate / Cadence</h2>
                  <PrajioudDivider className="mt-1 mb-3" />
                </div>
                <HeartRateLine
                  time={streams?.time ?? []}
                  hr={streams?.heartrate}
                  cadence={streams?.cadence}
                  cadenceMultiplier={cadenceMult}
                />
              </Card>
            </RingCard>
          </>
        )}
      </main>
    </Protected>
  );
}
