// src/components/charts/HeartRateLine.tsx
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, Legend } from "recharts";

type NumOrNull = number | null;

export default function HeartRateLine({
  time,
  hr,
  cadence,
  cadenceMultiplier = 1,
}: {
  time: number[];
  hr?: NumOrNull[];
  cadence?: NumOrNull[];
  cadenceMultiplier?: number;
}) {
  const data = time.map((t, i) => ({
    t,
    hr: hr?.[i] ?? null,
    cad: cadence?.[i] == null ? null : (cadence[i] as number) * cadenceMultiplier,
  }));

  return (
    <div className="w-full h-80">
      <ResponsiveContainer>
        <LineChart data={data}>
          <XAxis dataKey="t" tickFormatter={(s) => `${Math.round(Number(s) / 60)}m`} />
          <YAxis />
          <Tooltip />
          <Legend />
          {hr && (
            <Line
              type="monotone"
              dataKey="hr"
              dot={false}
              stroke="#8b5cf6"
              strokeWidth={2}
              name="hr"
            />
          )}
          {cadence && (
            <Line
              type="monotone"
              dataKey="cad"
              dot={false}
              stroke="#22c55e"
              strokeWidth={1.8}
              name="cadence (spm)"
            />
          )}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
