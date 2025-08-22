// lib/api.ts
import axios from "axios";

const api = axios.create({
  baseURL:
    process.env.NEXT_PUBLIC_API_BASE || // your existing var
    process.env.NEXT_PUBLIC_API_BASE_URL || // fallback if you switch names
    "http://localhost:8000/api", // safe local default
});

// Attach token on every request (from localStorage)
api.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("fiq_token");
    if (token) config.headers.Authorization = `Token ${token}`;
  }
  return config;
});

/* ----------------- Auth helpers ----------------- */
export async function signupApi(username: string, email: string, password: string) {
  const { data } = await api.post("/signup/", { username, email, password });
  const token = data?.token as string | undefined;
  if (!token) throw new Error("No token returned from signup");
  // persist + set header so app is authenticated immediately
  localStorage.setItem("fiq_token", token);
  api.defaults.headers.common.Authorization = `Token ${token}`;
  return data;
}

export async function loginApi(username: string, password: string) {
  const { data } = await api.post("/login/", { username, password });
  const token = data?.token as string | undefined;
  if (!token) throw new Error("No token returned from login");
  localStorage.setItem("fiq_token", token);
  api.defaults.headers.common.Authorization = `Token ${token}`;
  return data;
}

export async function meApi() {
  const { data } = await api.get("/me/");
  return data;
}

/* ----------------- Coach endpoints (yours) ----------------- */
export const listConversations = () =>
  api.get("/coach/conversations/").then((r) => r.data.conversations);

export const createConversation = (title?: string) =>
  api.post("/coach/conversations/create/", { title }).then((r) => r.data);

export const deleteConversation = (conversationId: number) =>
  api.delete(`/coach/conversations/${conversationId}/`).then(() => true);

export const getConversationMessages = (conversationId: number) =>
  api.get(`/coach/conversations/${conversationId}/messages/`).then((r) => r.data);

export const askCoach = (question: string, conversationId?: number | null) =>
  api
    .post("/coach/ask/", { question, conversation_id: conversationId ?? undefined })
    .then((r) => r.data);

export default api;
