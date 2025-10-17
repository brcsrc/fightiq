"use client";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Cell,
  CartesianGrid,
} from "recharts";

type Row = { zone: string; minutes: number };

const ZONE_COLORS: Record<string, string> = {
  Z1: "#0ea5e9",      // sky-500
  Z2: "#10b981",      // emerald-500
  Z3: "#f59e0b",      // yellow-500
  Z4: "#fb923c",      // orange-400/500
  Z5: "#ef4444",      // red-500
};

export default function TimeInZoneBar({ data }: { data: Row[] }) {
  const rows: Row[] =
    (data ?? []).map((d) => ({ ...d, zone: d.zone.toUpperCase() })) ?? [];

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart
          data={rows}
          margin={{ top: 4, right: 8, left: 0, bottom: 0 }}
        >
          <CartesianGrid vertical={false} strokeOpacity={0.08} />
          <XAxis dataKey="zone" />
          <YAxis allowDecimals={false} />
          <Tooltip
            formatter={(v) => [`${v as number} min`, "Time"]}
            labelFormatter={(z) => `${z}`}
          />
          <Bar dataKey="minutes" radius={[6, 6, 0, 0]}>
            {rows.map((r, i) => (
              <Cell
                key={i}
                fill={ZONE_COLORS[r.zone] ?? "#8884d8"}
              />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
