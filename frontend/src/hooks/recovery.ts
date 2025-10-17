import { useQuery } from "@tanstack/react-query";
import api from "@/lib/api";
import type { RecoverySummary } from "@/lib/types";

export function useRecoveryScore(date?: string) {
  return useQuery({
    queryKey: ["recovery", "score", date ?? "today"],
    queryFn: async () => {
      const params = date ? { params: { date } } : undefined;
      return (await api.get("/recovery/score/", params as any)).data as {
        date: string; score: number; base: number; modifier: number;
        acute_3d: number; chronic_7d: number; load: number;
      };
    },
  });
}

export function useDashboardSummary() {
  return useQuery({
    queryKey: ["dashboard", "summary"],
    queryFn: async () =>
      (await api.get<RecoverySummary>("/dashboard/summary/")).data,
  });
}

export function useRecoveryTrend(range = "28d") {
  return useQuery({
    queryKey: ["recovery", "trend", range],
    queryFn: async () =>
      (await api.get(`/recovery/trend/`, { params: { range } })).data as Array<{
        date: string; score: number; base: number; modifier: number;
        acute_3d: number; chronic_7d: number; load: number;
      }>,
  });
}

export type ZoneTrendPoint = {
  date: string; // YYYY-MM-DD
  Z1: number; Z2: number; Z3: number; Z4: number; Z5: number;
  total_min: number;
};

export function useZoneTrend(days = 28) {
  return useQuery({
    queryKey: ["recovery", "zone-trend", days],
    queryFn: async () =>
      (await api.get<ZoneTrendPoint[]>(`/recovery/zones/trend/`, { params: { days } })).data,
  });
}