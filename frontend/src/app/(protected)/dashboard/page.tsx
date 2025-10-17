"use client";
import Protected from "@/hooks/Protected";
import TopNav from "@/components/common/TopNav";
import { useQuery } from "@tanstack/react-query";
import api from "@/lib/api";
import RecoveryCard from "@/components/recovery/RecoveryCard";
import YesterdayZoneMix from "@/components/recovery/YesterdayZoneMix";
import { useDashboardSummary, useZoneTrend } from "@/hooks/recovery";
import LoadRow from "@/components/recovery/LoadRow";
import Link from "next/link";
import { Card } from "@/components/ui/card"; 
import { iconForType } from "@/components/workouts/typeIcons";

type Workout = {
  id: number;
  workout_type: number | { id: number; name: string };
  duration: number; // seconds from API
  calories?: number | null;
  date: string; // YYYY-MM-DD
  avg_hr?: number | null;
  distance?: string | number | null; // DecimalField often serialized as string
  source_name?: string | null;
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

export default function DashboardPage() {
  const { data: summary, isLoading: loadingSummary } = useDashboardSummary();

  const { data: recent, isLoading: loadingRecent } = useQuery({
    queryKey: ["workouts", "recent"],
    queryFn: async () =>
      (await api.get<Workout[]>("/workouts/")).data.slice(0, 6),
  });

  const { data: zones } = useZoneTrend(28);
  const yesterday =
    zones && zones.length >= 2 ? zones[zones.length - 2] : undefined;

  return (
    <Protected>
      <TopNav />
      <main className="container mx-auto p-4 space-y-6">
        {/* Top row: Recovery score + Yesterday zone mix */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <RecoveryCard loading={loadingSummary} summary={summary} />
          <YesterdayZoneMix point={yesterday} />
        </div>

        {/* LoadRow */}
        {summary && (
          <LoadRow
            todayLoad={summary.load}
            acuteLoad={summary.acute_3d}
            chronicLoad={summary.chronic_7d}
          />
        )}

        {/* Recent workouts */}
        <section className="space-y-3">
          <div className="mb-2">
            <h2 className="text-lg font-semibold">Recent Workouts</h2>
          </div>

          {/* fixed row height so everything lines up perfectly */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 auto-rows-[132px]">
            {loadingRecent &&
              Array.from({ length: 3 }).map((_, i) => (
                <Card key={i} className="h-[128px] p-4 animate-pulse" />
              ))}

            {recent?.map((w) => {
              const typeName =
                typeof w.workout_type === "object"
                  ? w.workout_type.name
                  : TYPE_LABELS[w.workout_type] ?? `Type #${w.workout_type}`;

              const dist =
                typeof w.distance === "string"
                  ? parseFloat(w.distance)
                  : (w.distance ?? 0);

              const mins = Math.round((w.duration ?? 0) / 60);
              const Icon = iconForType(typeName);
              const title = (w.source_name || "").trim() || typeName;

              return (
                <Link key={w.id} href={`/workouts/${w.id}`} className="block">
                  <Card className="relative h-[128px] p-4 rounded-xl bg-card hover:bg-muted transition flex flex-col justify-between overflow-hidden">
                    {/* prajioud ribbon */}
                    <span
                      className="pointer-events-none absolute left-3 -top-[3px] h-[6px] w-24 rounded-full"
                      style={{
                        background:
                          "linear-gradient(90deg,#A51931 0 25%,#FFFFFF 25% 40%,#2D2A4A 40% 60%,#FFFFFF 60% 75%,#A51931 75% 100%)",
                      }}
                    />
                    <div className="flex items-center gap-2 font-medium truncate">
                      <Icon className="h-4 w-4 opacity-80" />
                      <span className="truncate">
                        {title} • {typeName}
                      </span>
                    </div>
                    <div className="text-sm opacity-80 truncate">
                      {w.date} · {mins} min
                      {w.avg_hr ? ` · Avg HR ${w.avg_hr} bpm` : ""}
                      {dist ? ` · ${dist.toFixed(1)} km` : ""}
                      {w.calories ? ` · ${w.calories} kcal` : ""}
                    </div>
                  </Card>
                </Link>
              );
            })}
          </div>
        </section>
      </main>
    </Protected>
  );
}
