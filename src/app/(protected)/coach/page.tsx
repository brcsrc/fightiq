// app/coach/page.tsx
"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import {
  askCoach,
  listConversations,
  createConversation,
  getConversationMessages,
  deleteConversation,
} from "@/lib/api";

import AppBackdrop from "@/components/common/AppBackDrop";
import RingCard from "@/components/common/RingCard"
import PrajioudDivider from "@/components/common/PrajioudDivider";

type Msg = {
  role: "user" | "coach";
  text: string;
  drills?: string[];
  caution?: string;
  createdAt?: string;
};

type Convo = { id: number; title: string; updated_at: string };

export default function CoachPage() {
  const [convos, setConvos] = useState<Convo[]>([]);
  const [activeId, setActiveId] = useState<number | null>(null);
  const [messages, setMessages] = useState<Msg[]>([]);
  const [q, setQ] = useState("");
  const [loading, setLoading] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => { listConversations().then(setConvos); }, []);
  useEffect(() => {
    const el = scrollRef.current;
    if (el) el.scrollTo({ top: el.scrollHeight, behavior: "smooth" });
  }, [messages]);

  const openConvo = async (id: number) => {
    setActiveId(id);
    const data = await getConversationMessages(id);
    setMessages(data.messages);
  };

  const startNew = async () => {
    const c = await createConversation("New chat");
    setConvos((xs) => [{ id: c.id, title: c.title, updated_at: c.created_at }, ...xs]);
    setActiveId(c.id);
    setMessages([]);
  };

  const send = async () => {
    const question = q.trim();
    if (!question || loading) return;

    let convoId = activeId;
    if (!convoId) {
      const c = await createConversation("New chat");
      setConvos((xs) => [{ id: c.id, title: c.title, updated_at: c.created_at }, ...xs]);
      convoId = c.id;
      setActiveId(convoId);
    }

    setQ("");
    setMessages((m) => [...m, { role: "user", text: question }]);
    setLoading(true);
    try {
      const res = await askCoach(question, convoId ?? undefined);
      if (!activeId && res.conversation_id) setActiveId(res.conversation_id);

      setMessages((m) => [
        ...m,
        { role: "coach", text: res.answer, drills: res.drills || [], caution: res.caution || "" },
      ]);

      const latestId = res.conversation_id ?? convoId!;
      setConvos((xs) => {
        const title =
          res.conversation_title ||
          xs.find((x) => x.id === latestId)?.title ||
          question.slice(0, 60);
        const rest = xs.filter((x) => x.id !== latestId);
        return [{ id: latestId, title, updated_at: new Date().toISOString() }, ...rest];
      });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="relative min-h-screen text-white">
      <AppBackdrop level="medium" />

      {/* Top bar (no prajioud here) */}
      <div className="sticky top-0 z-30 border-b border-white/10 bg-black/40 backdrop-blur">
        <div className="container mx-auto flex items-center justify-between px-4 py-3">
          <h1 className="text-xl font-semibold">Coach Chat</h1>
          <div className="flex items-center gap-2">
            <Button variant="outline" size="sm" onClick={startNew}>+ New Chat</Button>
            <Link href="/dashboard">
              <Button variant="outline" size="sm">← Back to Dashboard</Button>
            </Link>
          </div>
        </div>
      </div>

      <div className="container mx-auto grid grid-cols-12 gap-5 p-4">
        {/* Sidebar */}
        <aside className="col-span-12 md:col-span-4 lg:col-span-3">
          <RingCard className="rounded-2xl">
            <div className="relative rounded-2xl border border-white/10 bg-background/40 p-3 shadow-[0_0_60px_-30px_rgba(0,0,0,0.85)]">
              {/* Prajioud stripe on top of sidebar card */}
              <PrajioudDivider className="pointer-events-none absolute -top-[6px] left-4 w-28" />

              <div className="mb-2 text-sm font-semibold opacity-80">Your chats</div>
              <div className="space-y-1 max-h-[70vh] overflow-y-auto pr-1">
                {convos.map((c) => (
                  <div
                    key={c.id}
                    className={`group flex items-start gap-2 rounded-xl px-3 py-2 text-sm transition-colors hover:bg-white/10 ${
                      activeId === c.id ? "bg-white/10" : ""
                    }`}
                  >
                    <button
                      onClick={() => openConvo(c.id)}
                      className="flex-1 text-left"
                      title={c.title}
                    >
                      <div className="line-clamp-2">{c.title}</div>
                      <div className="text-xs opacity-60">
                        {new Date(c.updated_at).toLocaleString()}
                      </div>
                    </button>

                    <button
                      onClick={async (e) => {
                        e.stopPropagation();
                        const ok = confirm("Delete this chat? This cannot be undone.");
                        if (!ok) return;
                        try {
                          await deleteConversation(c.id);
                          setConvos((xs) => xs.filter((x) => x.id !== c.id));
                          if (activeId === c.id) {
                            setActiveId(null);
                            setMessages([]);
                          }
                        } catch {
                          // toast optionally
                        }
                      }}
                      className="opacity-0 group-hover:opacity-100 text-xs px-2 py-1 rounded border border-white/20 hover:bg-white/10"
                      title="Delete chat"
                      aria-label="Delete chat"
                    >
                      🗑️
                    </button>
                  </div>
                ))}
                {convos.length === 0 && <div className="text-xs opacity-60">No chats yet.</div>}
              </div>
            </div>
          </RingCard>
        </aside>

        {/* Chat panel */}
        <main className="col-span-12 md:col-span-8 lg:col-span-9">
          <RingCard className="rounded-2xl">
            <div className="relative rounded-2xl border border-white/10 bg-background/40 p-4 shadow-[0_0_60px_-30px_rgba(0,0,0,0.85)]">
              {/* Prajioud stripe on top of chat card */}
              <PrajioudDivider className="pointer-events-none absolute -top-[6px] left-4 w-28" />

              <div ref={scrollRef} className="h-[60vh] overflow-y-auto pr-1">
                {messages.map((m, i) => (
                  <div
                    key={i}
                    className={`mb-3 rounded-xl p-3 border ${
                      m.role === "coach"
                        ? "bg-neutral-900/85 border-emerald-400/20"
                        : "bg-neutral-800/80 border-white/10"
                    }`}
                  >
                    <div className="text-xs font-semibold opacity-70">
                      {m.role === "coach" ? "Coach" : "You"}
                    </div>
                    <div className="mt-1 whitespace-pre-wrap text-sm leading-relaxed">{m.text}</div>

                    {m.drills?.length ? (
                      <ul className="mt-2 list-disc list-inside text-sm opacity-90">
                        {m.drills.map((d, j) => <li key={j}>{d}</li>)}
                      </ul>
                    ) : null}

                    {m.caution ? (
                      <div className="mt-2 text-xs px-2 py-1 rounded bg-yellow-900/30 border border-yellow-700/40">
                        ⚠️ {m.caution}
                      </div>
                    ) : null}
                  </div>
                ))}
              </div>

              <div className="mt-3 flex gap-2">
                <input
                  className="flex-1 rounded-xl border border-white/10 bg-black/50 px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-white/20"
                  value={q}
                  onChange={(e) => setQ(e.target.value)}
                  onKeyDown={(e) => (e.key === "Enter" ? send() : null)}
                  placeholder="Ask about clinch entries, taper week, etc."
                />
                <Button onClick={send} disabled={loading} className="rounded-xl">
                  {loading ? "Sending…" : "Send"}
                </Button>
              </div>
            </div>
          </RingCard>
        </main>
      </div>
    </div>
  );
}
