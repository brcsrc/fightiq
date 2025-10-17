// src/components/recovery/YesterdayZoneMix.tsx
"use client";
import { Card } from "@/components/ui/card";
import type { ZoneTrendPoint } from "@/hooks/recovery";

function pct(part: number, total: number) {
  return total > 0 ? Math.round((part / total) * 100) : 0;
}

// Tailwind color classes per zone
const ZONE_COLORS: Record<"Z1" | "Z2" | "Z3" | "Z4" | "Z5", string> = {
  Z1: "bg-sky-500",
  Z2: "bg-emerald-500",
  Z3: "bg-yellow-500",
  Z4: "bg-orange-500",
  Z5: "bg-red-500",
};

export default function YesterdayZoneMix({
  point,
  className = "",
}: {
  point?: ZoneTrendPoint;
  className?: string;
}) {
  if (!point || point.total_min === 0) {
    return (
      <Card className={`p-4 h-full relative ${className}`}>
        {/* top prajioud ribbon */}
        <span
          className="absolute left-4 -top-[3px] h-[6px] w-28 rounded-full"
          style={{
            background:
              "linear-gradient(90deg,#A51931 0 25%,#FFFFFF 25% 40%,#2D2A4A 40% 60%,#FFFFFF 60% 75%,#A51931 75% 100%)",
          }}
        />
        No zones recorded yesterday.
      </Card>
    );
  }

  const items = [
    { key: "Z1", label: "Zone 1", v: point.Z1 },
    { key: "Z2", label: "Zone 2", v: point.Z2 },
    { key: "Z3", label: "Zone 3", v: point.Z3 },
    { key: "Z4", label: "Zone 4", v: point.Z4 },
    { key: "Z5", label: "Zone 5", v: point.Z5 },
  ] as const;

  return (
    <Card className={`p-4 space-y-3 h-full relative ${className}`}>
      {/* top prajioud ribbon */}
      <span
        className="absolute left-4 -top-[3px] h-[6px] w-28 rounded-full"
        style={{
          background:
            "linear-gradient(90deg,#A51931 0 25%,#FFFFFF 25% 40%,#2D2A4A 40% 60%,#FFFFFF 60% 75%,#A51931 75% 100%)",
        }}
      />

      <div className="font-medium">Yesterday zone mix</div>

      <div className="space-y-2">
        {items.map(({ key, label, v }) => {
          const p = pct(v, point.total_min);
          return (
            <div key={key} className="flex items-center gap-2">
              {/* Label + color dot */}
              <div className="w-16 shrink-0 flex items-center gap-2 text-sm">
                <span className={`h-2 w-2 rounded-full ${ZONE_COLORS[key]}`} />
                <span className="tabular-nums">{label}</span>
              </div>

              {/* Track */}
              <div className="relative flex-1 h-2 rounded bg-muted/70 overflow-hidden">
                <div
                  className={`h-full rounded ${ZONE_COLORS[key]} transition-[width] duration-500 ease-out`}
                  style={{ width: `${p}%` }}
                  aria-label={`${label} ${p}%`}
                />
              </div>

              {/* Numbers */}
              <div className="w-24 shrink-0 text-right text-sm opacity-80 tabular-nums">
                {Math.round(v)} min • {p}%
              </div>
            </div>
          );
        })}
      </div>

      {/* Footer: total + mini legend */}
      <div className="flex items-center justify-between text-sm opacity-75">
        <span>Total: {Math.round(point.total_min)} min</span>
        <div className="hidden sm:flex items-center gap-3">
          {Object.entries(ZONE_COLORS).map(([k, cls]) => (
            <span key={k} className="inline-flex items-center gap-1">
              <span className={`h-2 w-2 rounded-full ${cls}`} />
              <span className="text-xs">{k.replace("Z", "Zone ")}</span>
            </span>
          ))}
        </div>
      </div>
    </Card>
  );
}
