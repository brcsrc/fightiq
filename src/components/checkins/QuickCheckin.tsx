"use client";
import { useState } from "react";
import api from "@/lib/api";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Slider } from "@/components/ui/slider";

export default function QuickCheckin() {
  const [fatigue, setFatigue] = useState(5);
  const [soreness, setSoreness] = useState(5);
  const [mood, setMood] = useState(5);
  const [loading, setLoading] = useState(false);

  async function submit() {
    setLoading(true);
    try {
      await api.post("/checkins/", { fatigue, soreness, mood });
    } finally { setLoading(false); }
  }

  return (
    <Card className="p-4 space-y-3">
      <div className="font-medium">Quick Add Check-in</div>
      <div className="space-y-1">
        <label>Fatigue: {fatigue}</label>
        <Slider defaultValue={[fatigue]} onValueChange={(v) => setFatigue(v[0])} min={1} max={10} step={1} />
      </div>
      <div className="space-y-1">
        <label>Soreness: {soreness}</label>
        <Slider defaultValue={[soreness]} onValueChange={(v) => setSoreness(v[0])} min={1} max={10} step={1} />
      </div>
      <div className="space-y-1">
        <label>Mood: {mood}</label>
        <Slider defaultValue={[mood]} onValueChange={(v) => setMood(v[0])} min={1} max={10} step={1} />
      </div>
      <Button onClick={submit} disabled={loading} className="w-full">Save</Button>
    </Card>
  );
}
