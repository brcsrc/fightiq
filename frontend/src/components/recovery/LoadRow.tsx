"use client";
import { Card } from "@/components/ui/card";
import { Tooltip, TooltipTrigger, TooltipContent, TooltipProvider } from "@/components/ui/tooltip";
import RingCard from "@/components/common/RingCard";

type Props = { todayLoad: number; acuteLoad: number; chronicLoad: number };

function messageToday(v: number) {
  if (v === 0) return "No training logged yet today.";
  if (v < 50) return "Light session — you can increase volume if planned.";
  if (v < 100) return "Moderate day — solid effort.";
  return "Heavy training today — consider balancing with recovery.";
}
function messageAcute(v: number) {
  if (v < 20) return "Low acute load — little fatigue accumulated.";
  if (v < 50) return "Balanced training load.";
  if (v < 80) return "High acute load — risk of short-term fatigue.";
  return "Very high acute load — taper intensity.";
}
function messageChronic(v: number) {
  if (v < 10) return "Low chronic load — baseline fitness low.";
  if (v < 30) return "Healthy training volume.";
  if (v < 50) return "Solid training base.";
  return "High training base — ensure recovery to sustain performance.";
}

export default function LoadRow({ todayLoad, acuteLoad, chronicLoad }: Props) {
  const items = [
    {
      label: "Today’s Load",
      value: todayLoad,
      tooltip: "Total training load from workouts logged today.",
      message: messageToday(todayLoad),
    },
    {
      label: "Acute (3-day)",
      value: acuteLoad,
      tooltip: "Average training load across the past 3 days. High values may indicate fatigue risk.",
      message: messageAcute(acuteLoad),
    },
    {
      label: "Chronic (7-day)",
      value: chronicLoad,
      tooltip: "Average training load across the past 7 days. Represents your fitness baseline.",
      message: messageChronic(chronicLoad),
    },
  ];

  return (
    <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
      <TooltipProvider>
        {items.map((it) => (
          <RingCard key={it.label}>
            <Card className="relative p-4 group transition hover:shadow-lg">
              {/* prajioud mini ribbon */}
              <span
                className="absolute left-4 -top-[3px] h-[6px] w-28 rounded-full"
                style={{
                  background:
                    "linear-gradient(90deg,#A51931 0 25%,#FFFFFF 25% 40%,#2D2A4A 40% 60%,#FFFFFF 60% 75%,#A51931 75% 100%)",
                }}
              />
              <div className="flex items-center gap-2">
                <div className="font-medium">{it.label}</div>
                <Tooltip>
                  <TooltipTrigger asChild>
                    <span className="cursor-pointer text-muted-foreground">?</span>
                  </TooltipTrigger>
                  <TooltipContent>{it.tooltip}</TooltipContent>
                </Tooltip>
              </div>
              <div className="text-2xl font-semibold tabular-nums">{it.value.toFixed(2)}</div>
              <div className="text-sm opacity-75">{it.message}</div>
            </Card>
          </RingCard>
        ))}
      </TooltipProvider>
    </div>
  );
}
