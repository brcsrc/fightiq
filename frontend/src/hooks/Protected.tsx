"use client";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { useAuth } from "@/hooks/use-auth";

export default function Protected({ children }: { children: React.ReactNode }) {
  const { token } = useAuth();
  const router = useRouter();
  useEffect(() => {
    if (token === null) {
      const t = localStorage.getItem("fiq_token");
      if (!t) router.replace("/login");
    }
  }, [token, router]);
  return <>{children}</>;
}
