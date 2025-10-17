// lib/recoveryAdvice.ts
export type Tone = "danger" | "warn" | "ok" | "good" | "peak";

export function acwr(acute: number, chronic: number): number {
  const eps = 1e-6;
  return acute / Math.max(chronic, eps);
}

export function scoreToAdvice(score: number, acwrVal: number, drivers: string[] = []) {
  let tone: Tone, headline: string, action: string;

  if (score <= 39) {
    tone = "danger";
    headline = "Recover / technique only";
    action = "Skip max‑intensity work, prioritize sleep & mobility.";
  } else if (score <= 59) {
    tone = "warn";
    headline = "Caution — reduce intensity";
    action = "Cut volume 20–40% and avoid hard sparring.";
  } else if (score <= 74) {
    tone = "ok";
    headline = "Solid — keep it quality";
    action = "Do skill/tempo work, cap volume. No hero sets.";
  } else if (score <= 89) {
    tone = "good";
    headline = "Good to push";
    action = "Full session OK; monitor fatigue signals.";
  } else {
    tone = "peak";
    headline = "Primed — great day to peak";
    action = "Green light for hard work or testing.";
  }

  // Short ACWR explainer
  const ratioTxt = `ACWR ${acwrVal.toFixed(2)} (3‑day ÷ 7‑day).`;

  // Translate key drivers into plain English
  const driverNotes: Record<string, string> = {
    "High acute load": "Recent 3‑day load is high vs your 7‑day baseline.",
    "Much lower than usual load": "Recent 3‑day load is well below baseline.",
    "Stress high": "Self‑reported stress elevated — extend warm‑up, down‑shift intensity.",
    "Fatigue high": "Fatigue elevated — expect slower recoveries between rounds.",
    "Soreness high": "DOMS high — reduce eccentric/impact work.",
    "Low sleep quality": "Poor sleep — keep RPE lower and finish with easy cardio.",
    "Elevated resting HR": "RHR up — likely under‑recovered.",
    "Illness reported": "You reported illness — avoid intensity today.",
    "High Z4/Z5 yesterday": "Lots of Z4/Z5 yesterday — legs may feel heavy today.",
  };

  const driverHelp = drivers
    .map(d => driverNotes[d])
    .filter(Boolean)
    .join(" ");

  return { tone, headline, action, ratioTxt, driverHelp };
}
