// src/components/recovery/RecoveryCard.tsx
"use client";
import { Card } from "@/components/ui/card";
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip";
import { acwr, scoreToAdvice } from "@/lib/recoveryAdvice";

type Summary = {
  score: number; base: number; modifier: number; acute_3d: number; chronic_7d: number; load: number; drivers?: string[];
};

function acwrLabel(r: number) {
  if (!isFinite(r) || r <= 0) return "n/a";
  if (r < 0.6) return "very low";
  if (r < 0.8) return "low";
  if (r <= 1.2) return "balanced";
  if (r <= 1.4) return "elevated";
  if (r <= 2.0) return "high";
  return "very high";
}

export default function RecoveryCard({ loading, summary }: { loading?: boolean; summary?: Summary }) {
  if (loading) return <Card className="h-64 animate-pulse" />;

  const score   = Math.round(summary?.score ?? 0);
  const base    = Math.round(summary?.base ?? 0);
  const mod     = Math.round(summary?.modifier ?? 0);
  const acute   = summary?.acute_3d ?? 0;
  const chronic = summary?.chronic_7d ?? 0;
  const ratio   = acwr(acute, chronic);
  const ratioStr  = isFinite(ratio) ? ratio.toFixed(2) : "n/a";
  const ratioQual = acwrLabel(ratio);
  const drivers   = summary?.drivers ?? [];
  const { tone, headline, action, ratioTxt } = scoreToAdvice(score, ratio, drivers);

  const ring =
    tone === "danger" ? "ring-red-500/40" :
    tone === "warn"   ? "ring-amber-500/40" :
    tone === "ok"     ? "ring-yellow-500/40" :
    tone === "good"   ? "ring-emerald-500/40" :
                        "ring-teal-500/40";

  return (
    <Card className={`relative p-6 rounded-3xl ring-1 min-h-[260px] ${ring}`}>
      {/* prajioud stripe — TOP ONLY */}
      <span
        className="absolute left-6 -top-[3px] h-[6px] w-36 rounded-full"
        style={{
          background:
            "linear-gradient(90deg,#A51931 0 25%,#FFFFFF 25% 40%,#2D2A4A 40% 60%,#FFFFFF 60% 75%,#A51931 75% 100%)",
        }}
      />

      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="text-5xl font-black leading-none">{score}</div>
          <div className="mt-1 text-sm opacity-80">Recovery Score</div>
        </div>
        <div className="flex flex-wrap gap-2">
          {drivers.map((t) => (
            <span key={t} className="rounded-xl border border-white/10 bg-white/5 px-2 py-1 text-xs">
              {t}
            </span>
          ))}
        </div>
      </div>

      <div className="mt-4 space-y-1">
        <p className="text-base font-semibold">{headline}</p>
        <p className="text-sm opacity-90">{action}</p>
      </div>

      <div className="mt-4 space-y-2 text-sm">
        <TooltipProvider>
          <div className="flex items-center gap-2">
            <span className="font-medium">Base {base} + Mod {mod} → {score}</span>
            <Tooltip>
              <TooltipTrigger className="rounded-md px-1 py-0.5 text-xs opacity-70 hover:opacity-100 border border-white/10">?</TooltipTrigger>
              <TooltipContent className="max-w-xs text-xs">
                <p><b>Base</b> comes from acute vs. chronic training load. <b>Mod</b> adjusts for sleep, soreness, fatigue, stress, resting HR, and illness.</p>
              </TooltipContent>
            </Tooltip>
          </div>
          <div className="flex items-center gap-2">
            <span>Load ratio (3-day ÷ 7-day): <b>{ratioStr}×</b> — <b>{ratioQual}</b></span>
            <Tooltip>
              <TooltipTrigger className="rounded-md px-1 py-0.5 text-xs opacity-70 hover:opacity-100 border border-white/10">?</TooltipTrigger>
              <TooltipContent className="max-w-xs text-xs">
                <p>{ratioTxt}</p>
              </TooltipContent>
            </Tooltip>
          </div>
        </TooltipProvider>
      </div>
    </Card>
  );
}
