// frontend/src/hooks/me.ts
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import api from "@/lib/api";

type Me = { id: number; username: string; email: string };

export function useMe() {
  return useQuery({
    queryKey: ["me"],
    queryFn: async (): Promise<Me> => (await api.get("/me/")).data,
  });
}

export function useUpdateMe() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (payload: Partial<Me>) => (await api.patch("/me/", payload)).data,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["me"] }),
  });
}

export function useChangePassword() {
  return useMutation({
    mutationFn: async (payload: { old_password: string; new_password: string }) =>
      (await api.post("/me/password/", payload)).data,
  });
}
