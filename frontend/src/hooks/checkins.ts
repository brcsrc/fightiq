import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import api from "@/lib/api";

export function useTodayCheckin() {
  return useQuery({
    queryKey: ["checkin", "today"],
    queryFn: async () =>
      (await api.get("/recovery/checkin/")).data as
        | { exists: false; date: string }
        | { exists: true; date: string; sleep_quality:number; soreness:number; fatigue:number; stress:number; resting_hr:number|null; illness:boolean },
  });
}

export function useCheckinHistory(startISO: string, endISO: string) {
  return useQuery({
    queryKey: ["checkins", "range", startISO, endISO],
    queryFn: async () =>
      (await api.get(`/recovery/checkins/`, { params: { start: startISO, end: endISO } })).data as Array<{
        date: string; sleep_quality:number; soreness:number; fatigue:number; stress:number; resting_hr:number|null; illness:boolean;
      }>,
  });
}

export function useUpsertCheckin() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (body: {
      sleep_quality:number; soreness:number; fatigue:number; stress:number;
      resting_hr?: number|null; illness?: boolean; date?: string
    }) => (await api.post("/recovery/checkin/", body)).data,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["checkin", "today"] });
      qc.invalidateQueries({ queryKey: ["recovery", "score"] });
      qc.invalidateQueries({ queryKey: ["recovery", "trend"] });
      qc.invalidateQueries({ queryKey: ["dashboard", "summary"] });
    },
  });
}
