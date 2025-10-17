// app/(protected)/recovery/page.tsx
"use client";
import Protected from "@/hooks/Protected";
import TopNav from "@/components/common/TopNav";
import { Card } from "@/components/ui/card";
import {
  useRecoveryTrend,
  useDashboardSummary,
  useZoneTrend,
} from "@/hooks/recovery";
import RecoveryCard from "@/components/recovery/RecoveryCard";
import RecoveryTrendLine from "@/components/charts/RecoveryTrendLine";
import ZoneStackedArea from "@/components/charts/ZoneStackedArea";
import YesterdayZoneMix from "@/components/recovery/YesterdayZoneMix";
import LoadRow from "@/components/recovery/LoadRow";

export default function RecoveryPage() {
  const { data: summary, isLoading: loadingSummary } = useDashboardSummary();
  const { data: trend, isLoading: loadingTrend } = useRecoveryTrend("28d");
  const { data: zones, isLoading: loadingZones } = useZoneTrend(28);

  // yesterday = second-to-last
  const yesterday =
    zones && zones.length >= 2 ? zones[zones.length - 2] : undefined;

  return (
    <Protected>
      <TopNav />
      <main className="container mx-auto p-4 space-y-6">
        <RecoveryCard loading={loadingSummary} summary={summary} />

        {summary ? (
          <LoadRow
            todayLoad={summary.load}
            acuteLoad={summary.acute_3d}
            chronicLoad={summary.chronic_7d}
          />
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <Card className="h-24 rounded-xl bg-muted animate-pulse" />
            <Card className="h-24 rounded-xl bg-muted animate-pulse" />
            <Card className="h-24 rounded-xl bg-muted animate-pulse" />
          </div>
        )}

        {/* Equal-size row: Trend + Yesterday mix */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 items-stretch">
          <Card className="p-4 min-h-[300px] h-full flex flex-col relative">
            {/* top prajioud ribbon */}
            <span
              className="absolute left-4 -top-[3px] h-[6px] w-28 rounded-full"
              style={{
                background:
                  "linear-gradient(90deg,#A51931 0 25%,#FFFFFF 25% 40%,#2D2A4A 40% 60%,#FFFFFF 60% 75%,#A51931 75% 100%)",
              }}
            />
            <div className="font-medium mb-2">28-day Recovery Trend</div>
            {loadingTrend ? (
              <div className="flex-1 h-64 animate-pulse rounded" />
            ) : (
              <div className="flex-1 min-h-[220px]">
                <RecoveryTrendLine data={trend ?? []} />
              </div>
            )}
          </Card>

          {/* Yesterday mix card stretches to match height */}
          <YesterdayZoneMix point={yesterday} className="min-h-[300px] h-full" />
        </div>

        {/* Full-width stacked zones + prajioud ribbon */}
        <Card className="p-4 relative">
          <span
            className="absolute left-4 -top-[3px] h-[6px] w-28 rounded-full"
            style={{
              background:
                "linear-gradient(90deg,#A51931 0 25%,#FFFFFF 25% 40%,#2D2A4A 40% 60%,#FFFFFF 60% 75%,#A51931 75% 100%)",
            }}
          />
          <div className="font-medium mb-2">
            Zone time (stacked) — last 28 days
          </div>
          {loadingZones ? (
            <div className="h-80 animate-pulse rounded" />
          ) : (
            <ZoneStackedArea data={zones ?? []} />
          )}
        </Card>
      </main>
    </Protected>
  );
}
