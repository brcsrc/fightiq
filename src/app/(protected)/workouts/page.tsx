"use client";
import Protected from "@/hooks/Protected";
import TopNav from "@/components/common/TopNav";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import api from "@/lib/api";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useEffect, useMemo, useState } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import Link from "next/link";
import { toast } from "sonner";
import { iconForType } from "@/components/workouts/typeIcons";

type Workout = {
  id: number;
  workout_type: number | { id: number; name: string };
  duration: number; // seconds
  calories?: number | null;
  date: string; // YYYY-MM-DD
  avg_hr?: number | null;
  distance?: string | number | null;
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
const ALL_TYPES = Object.values(TYPE_LABELS);

function typeNameOf(w: Workout) {
  return typeof w.workout_type === "object"
    ? w.workout_type.name
    : TYPE_LABELS[w.workout_type] ?? `Type #${w.workout_type}`;
}
function distanceNum(d?: string | number | null) {
  return typeof d === "string" ? parseFloat(d) : d ?? 0;
}
function mins(durationSec?: number) {
  return Math.round((durationSec ?? 0) / 60);
}

export default function WorkoutsPage() {
  const qc = useQueryClient();
  const router = useRouter();
  const search = useSearchParams();

  const [q, setQ] = useState("");
  const [typeFilter, setTypeFilter] = useState<string>("");
  const [start, setStart] = useState<string>("");
  const [end, setEnd] = useState<string>("");

  const { data, isLoading } = useQuery({
    queryKey: ["workouts"],
    queryFn: async () => (await api.get<Workout[]>("/workouts/")).data,
  });

  useEffect(() => {
    if (search.get("strava") === "connected") {
      (async () => {
        try {
          await api.get("/strava/sync/");
          toast.success("Strava connected. Sync complete.");
          await qc.invalidateQueries({ queryKey: ["workouts"] });
        } catch {
          toast.error("Connected, but sync failed.");
        } finally {
          const url = new URL(window.location.href);
          url.searchParams.delete("strava");
          router.replace(url.pathname + (url.search ? `?${url.searchParams}` : ""));
        }
      })();
    }
  }, [search, qc, router]);

  const filtered = useMemo(() => {
    if (!data) return [];
    return data
      .filter((w) => {
        const tname = typeNameOf(w);
        if (typeFilter && tname !== typeFilter) return false;

        if (q.trim()) {
          const needle = q.toLowerCase();
          const title = (w.source_name || "").toLowerCase();
          if (!title.includes(needle) && !tname.toLowerCase().includes(needle)) {
            return false;
          }
        }

        if (start && w.date < start) return false;
        if (end && w.date > end) return false;

        return true;
      })
      .sort((a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : 0));
  }, [data, q, typeFilter, start, end]);

  const noData = !isLoading && (!filtered || filtered.length === 0);

  return (
    <Protected>
      <TopNav />
      <main className="container mx-auto p-4 grid gap-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h1 className="text-xl font-semibold">Workouts</h1>
          <div className="flex gap-2">
            <Button
              onClick={async () => {
                const { data } = await api.get<{ authorize_url: string }>("/strava/authorize/");
                window.location.href = data.authorize_url;
              }}
            >
              Sync Strava
            </Button>
            <Button variant="secondary" asChild>
              <Link href="/workouts/new">Add Manual Workout</Link>
            </Button>
          </div>
        </div>

        {/* Filters row */}
        <Card className="p-3">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
            <Input
              placeholder="Search title or type…"
              value={q}
              onChange={(e) => setQ(e.target.value)}
            />
            <select
              value={typeFilter}
              onChange={(e) => setTypeFilter(e.target.value)}
              className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
            >
              <option value="">All types</option>
              {ALL_TYPES.map((t) => (
                <option key={t} value={t}>{t}</option>
              ))}
            </select>
            <Input type="date" value={start} onChange={(e) => setStart(e.target.value)} />
            <Input type="date" value={end} onChange={(e) => setEnd(e.target.value)} />
          </div>
        </Card>

        {isLoading && <Card className="h-24 p-4 animate-pulse" />}

        {noData ? (
          <Card className="p-6">
            <div className="font-medium mb-1">No workouts found</div>
            <div className="text-sm opacity-80">
              Try adjusting your filters, connect Strava, or add a manual workout.
            </div>
          </Card>
        ) : (
          // uniform grid rows + fixed-height cards
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 auto-rows-[132px]">
            {filtered.map((w) => {
              const tname = typeNameOf(w);
              const dist = distanceNum(w.distance);
              const durMin = mins(w.duration);
              const Icon = iconForType(tname);
              const title = (w.source_name || "").trim() || tname;

              return (
                <Link key={w.id} href={`/workouts/${w.id}`} className="block">
                  <Card className="relative h-[128px] p-4 hover:border-foreground/40 transition flex flex-col justify-between overflow-hidden">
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
                        {title} • {tname}
                      </span>
                    </div>
                    <div className="text-sm opacity-80 truncate">
                      {w.date} · {durMin} min
                      {w.avg_hr ? ` · Avg HR ${w.avg_hr} bpm` : ""}
                      {dist ? ` · ${dist.toFixed(1)} km` : ""}
                      {w.calories ? ` · ${w.calories} kcal` : ""}
                    </div>
                  </Card>
                </Link>
              );
            })}
          </div>
        )}
      </main>
    </Protected>
  );
}
