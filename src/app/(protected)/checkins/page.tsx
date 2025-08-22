// app/(protected)/checkins/page.tsx
"use client";
import Protected from "@/hooks/Protected";
import TopNav from "@/components/common/TopNav";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useTodayCheckin, useCheckinHistory, useUpsertCheckin } from "@/hooks/checkins";
import { useEffect, useMemo, useState } from "react";

function iso(d: Date) { return d.toISOString().slice(0, 10); }

export default function CheckInsPage() {
  const today = useTodayCheckin();

  // history window: last 60 days
  const endISO = useMemo(() => iso(new Date()), []);
  const startISO = useMemo(() => { const d = new Date(); d.setDate(d.getDate() - 59); return iso(d); }, []);
  const history = useCheckinHistory(startISO, endISO);

  const upsert = useUpsertCheckin();

  // form state
  const [sleep_quality, setSleep] = useState(3);
  const [soreness, setSore] = useState(3);
  const [fatigue, setFatigue] = useState(3);
  const [stress, setStress] = useState(3);
  const [resting_hr, setRhr] = useState<number | null>(null);
  const [illness, setIll] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  // (keep UX: don’t prefill automatically)
  useEffect(() => {
    if (today.data && "exists" in today.data && today.data.exists) {
      // no-op
    }
  }, [today.data]);

  // inline edit state
  const [editDate, setEditDate] = useState<string | null>(null);

  const submit = (date?: string) => {
    setMessage(null);
    upsert.mutate(
      { sleep_quality, soreness, fatigue, stress, resting_hr, illness, date },
      {
        onSuccess: async () => {
          // 🔁 force fresh data
          await Promise.allSettled([today.refetch(), history.refetch()]);
          setMessage("Check-in saved");
          setEditDate(null);
          setTimeout(() => setMessage(null), 1200);
        },
        onError: () => setMessage("Save failed"),
      }
    );
  };

  const showFormForToday =
    today.isLoading ? false :
    (today.data && "exists" in today.data && today.data.exists) ? false : true;

  return (
    <Protected>
      <TopNav />
      <main className="container mx-auto p-4 space-y-6">
        {/* State A: no check-in for today -> show form */}
        {showFormForToday && (
          <Card className="p-4 space-y-4">
            <h1 className="text-xl font-semibold">Daily Check-in</h1>
            <Field label="Sleep quality (1–5)" value={sleep_quality} onChange={setSleep} />
            <Field label="Soreness (1–5)" value={soreness} onChange={setSore} />
            <Field label="Fatigue (1–5)" value={fatigue} onChange={setFatigue} />
            <Field label="Stress (1–5)" value={stress} onChange={setStress} />
            <div className="space-y-2">
              <Label>Resting HR (optional)</Label>
              <Input
                type="number"
                placeholder="bpm"
                value={resting_hr ?? ""}
                onChange={(e) => setRhr(e.target.value ? Number(e.target.value) : null)}
              />
            </div>
            <label className="flex items-center gap-2">
              <input
                type="checkbox"
                checked={illness}
                onChange={(e) => setIll(e.target.checked)}
                className="h-4 w-4"
              />
              Illness
            </label>

            <div className="flex items-center gap-3">
              <Button onClick={() => submit()} disabled={upsert.isPending}>
                {upsert.isPending ? "Saving..." : "Submit check-in"}
              </Button>
              {message && <span className="text-sm text-muted-foreground">{message}</span>}
            </div>
          </Card>
        )}

        {/* Past check-ins (scrollable) */}
        <Card className="p-4">
          <h2 className="text-lg font-medium mb-3">Past Check-ins</h2>

          {history.isLoading && <div className="h-16 animate-pulse rounded bg-muted/30" />}
          {!history.isLoading && (!history.data || history.data.length === 0) && (
            <div className="text-sm text-muted-foreground">No check-ins yet.</div>
          )}

          <div className="max-h-[480px] overflow-y-auto pr-2">
            <ul className="divide-y">
              {history.data?.slice().reverse().map((c) => (
                <li key={c.date} className="py-3 flex items-start justify-between gap-4">
                  <div className="text-sm">
                    <div className="font-medium">{c.date}</div>
                    <div className="text-muted-foreground">
                      Sleep {c.sleep_quality} • Soreness {c.soreness} • Fatigue {c.fatigue} •{" "}
                      Stress {c.stress} • RHR {c.resting_hr ?? "—"} • {c.illness ? "Ill" : "Healthy"}
                    </div>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => {
                        setEditDate(c.date);
                        setSleep(c.sleep_quality);
                        setSore(c.soreness);
                        setFatigue(c.fatigue);
                        setStress(c.stress);
                        setRhr(c.resting_hr);
                        setIll(c.illness);
                      }}
                    >
                      Edit
                    </Button>
                  </div>
                </li>
              ))}
            </ul>
          </div>
        </Card>

        {/* Inline editor for a selected past date */}
        {editDate && (
          <Card className="p-4 space-y-4">
            <h3 className="text-lg font-medium">Edit {editDate}</h3>
            <Field label="Sleep quality (1–5)" value={sleep_quality} onChange={setSleep} />
            <Field label="Soreness (1–5)" value={soreness} onChange={setSore} />
            <Field label="Fatigue (1–5)" value={fatigue} onChange={setFatigue} />
            <Field label="Stress (1–5)" value={stress} onChange={setStress} />
            <div className="space-y-2">
              <Label>Resting HR</Label>
              <Input
                type="number"
                placeholder="bpm"
                value={resting_hr ?? ""}
                onChange={(e) => setRhr(e.target.value ? Number(e.target.value) : null)}
              />
            </div>
            <label className="flex items-center gap-2">
              <input
                type="checkbox"
                checked={illness}
                onChange={(e) => setIll(e.target.checked)}
                className="h-4 w-4"
              />
              Illness
            </label>
            <div className="flex items-center gap-3">
              <Button onClick={() => submit(editDate)} disabled={upsert.isPending}>
                {upsert.isPending ? "Saving..." : "Save changes"}
              </Button>
              <Button variant="ghost" onClick={() => setEditDate(null)}>Cancel</Button>
              {message && <span className="text-sm text-muted-foreground">{message}</span>}
            </div>
          </Card>
        )}
      </main>
    </Protected>
  );
}

function Field({
  label, value, onChange,
}: { label: string; value: number; onChange: (n: number) => void }) {
  return (
    <div className="space-y-2">
      <Label>{label}</Label>
      <input
        type="range"
        min={1}
        max={5}
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
        className="w-full"
      />
      <div className="text-sm text-muted-foreground">Value: {value}</div>
    </div>
  );
}
