// src/components/charts/ZoneStackedArea.tsx
"use client";
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip, Legend } from "recharts";
import type { ZoneTrendPoint } from "@/hooks/recovery";

export default function ZoneStackedArea({ data }: { data: ZoneTrendPoint[] }) {
  return (
    <div className="w-full h-80">
      <ResponsiveContainer>
        <AreaChart data={data}>
          <XAxis dataKey="date" tick={{ fontSize: 12 }} />
          <YAxis tick={{ fontSize: 12 }} />
          <Tooltip formatter={(v: any) => `${v} min`} />
          <Legend />
          {/* Stacked by the same stackId */}
          <Area type="monotone" dataKey="Z1" stackId="z" fillOpacity={0.6} />
          <Area type="monotone" dataKey="Z2" stackId="z" fillOpacity={0.6} />
          <Area type="monotone" dataKey="Z3" stackId="z" fillOpacity={0.6} />
          <Area type="monotone" dataKey="Z4" stackId="z" fillOpacity={0.6} />
          <Area type="monotone" dataKey="Z5" stackId="z" fillOpacity={0.6} />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
