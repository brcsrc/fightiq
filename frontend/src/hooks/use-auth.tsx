"use client";
import { createContext, useContext, useEffect, useState } from "react";
import api from "@/lib/api";
import { useRouter } from "next/navigation";

type AuthCtx = {
  token: string | null;
  login: (username: string, password: string) => Promise<void>;
  signup: (username: string, email: string, password: string) => Promise<void>;
  logout: () => void;
};

const Ctx = createContext<AuthCtx | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [token, setToken] = useState<string | null>(null);

  // Load token on first render and set default header
  useEffect(() => {
    const t = localStorage.getItem("fiq_token");
    if (t) {
      setToken(t);
      api.defaults.headers.common["Authorization"] = `Token ${t}`;
    }
  }, []);

  async function signup(username: string, email: string, password: string) {
    try {
      const { data } = await api.post("/signup/", { username, email, password });
      const t = data?.token as string | undefined;
      if (!t) throw new Error("No token returned from signup");
      localStorage.setItem("fiq_token", t);
      setToken(t);
      api.defaults.headers.common["Authorization"] = `Token ${t}`;
    } catch (err: any) {
      if (err?.response?.data) {
        // Surface DRF validation errors to caller
        throw new Error(JSON.stringify(err.response.data));
      }
      throw new Error(err?.message || "Signup failed");
    }
  }

  async function login(username: string, password: string) {
    try {
      const { data } = await api.post("/login/", { username, password });
      const t = data?.token as string | undefined;
      if (!t) throw new Error("No token returned from login");
      localStorage.setItem("fiq_token", t);
      setToken(t);
      api.defaults.headers.common["Authorization"] = `Token ${t}`;
    } catch (err: any) {
      if (err?.response?.data) {
        throw new Error(JSON.stringify(err.response.data));
      }
      throw new Error(err?.message || "Login failed");
    }
  }

const router = useRouter();

function logout() {
  localStorage.removeItem("fiq_token");
  setToken(null);
  delete api.defaults.headers.common["Authorization"];
  router.replace("/"); // or "/login" if you want
}

  return (
    <Ctx.Provider value={{ token, signup, login, logout }}>
      {children}
    </Ctx.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error("useAuth must be used within an AuthProvider");
  return ctx;
}
