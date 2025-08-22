// components/CoachChat.tsx
"use client";

import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { askCoach } from "@/lib/api";

type Msg = {
  role: "user" | "coach";
  text: string;
  drills?: string[];
  caution?: string;
};

export default function CoachChat() {
  const [q, setQ] = useState("");
  const [messages, setMessages] = useState<Msg[]>([]);
  const [loading, setLoading] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  // auto-scroll to latest message
  useEffect(() => {
    const el = scrollRef.current;
    if (el) el.scrollTo({ top: el.scrollHeight, behavior: "smooth" });
  }, [messages]);

  const send = async () => {
    const question = q.trim();
    if (!question || loading) return;
    setQ("");
    setMessages((m) => [...m, { role: "user", text: question }]);
    setLoading(true);
    try {
      const { answer, drills, caution } = await askCoach(question);
      setMessages((m) => [
        ...m,
        { role: "coach", text: answer, drills: drills || [], caution: caution || "" },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="rounded-2xl border border-white/10 bg-white/5 p-4 shadow-[0_0_50px_-20px_rgba(0,0,0,0.6)]">
      {/* messages */}
      <div ref={scrollRef} className="h-[60vh] overflow-y-auto pr-1">
        {messages.map((m, i) =>
          m.role === "coach" ? (
            <div key={i} className="text-sm p-3 rounded-lg bg-neutral-900/90 mb-2">
              <strong>Coach:</strong>
              <div className="mt-1 whitespace-pre-wrap leading-relaxed">{m.text}</div>

              {m.drills && m.drills.length > 0 && (
                <ul className="mt-2 list-disc list-inside opacity-90">
                  {m.drills.map((d, j) => (
                    <li key={j}>{d}</li>
                  ))}
                </ul>
              )}

              {m.caution && m.caution.trim().length > 0 && (
                <div className="mt-2 text-xs px-2 py-1 rounded bg-yellow-900/30 border border-yellow-700/40">
                  ⚠️ {m.caution}
                </div>
              )}
            </div>
          ) : (
            <div key={i} className="text-sm p-3 rounded-lg bg-neutral-800/80 mb-2">
              <strong>You:</strong>
              <div className="mt-1 whitespace-pre-wrap leading-relaxed">{m.text}</div>
            </div>
          )
        )}
      </div>

      {/* input */}
      <div className="mt-3 flex gap-2">
        <input
          className="flex-1 rounded-lg border border-white/10 bg-black/40 px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-white/20"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          onKeyDown={(e) => (e.key === "Enter" ? send() : null)}
          placeholder="Ask about clinch entries, taper week, etc."
        />
        <Button onClick={send} disabled={loading}>
          {loading ? "Sending…" : "Send"}
        </Button>
      </div>
    </div>
  );
}
