# apps/coach/services.py
from django.conf import settings
from openai import OpenAI
import json
from dataclasses import dataclass
from typing import Literal, List
import logging

DEV_MODE = settings.DEBUG

# ---------------------------
# Types
# ---------------------------
Category = Literal[
    "fundamentals", "advanced_technique", "recovery", "mentality",
    "workout_plans", "training_methods", "injury_prevention", "nutrition", "other"
]
ALLOWED_CATEGORIES = {
    "fundamentals", "advanced_technique", "recovery", "mentality",
    "workout_plans", "training_methods", "injury_prevention", "nutrition", "other"
}

# ---------------------------
# Prompts
# ---------------------------
SYSTEM_PROMPT = """You are "FightIQ Coach", a professional Muay Thai coach.
Style: detailed, direct, practical, concise. Audience: active fighters doing two-a-days in Thailand.
Scope: fundamentals, advanced technique, pad/bag, sparring, clinch, footwork, drills, conditioning,
recovery (sleep/HRV/soreness), mindset, fight week, high-level weight cut, injury prevention, programming.

Safety: no diagnosis; be conservative on injuries/weight cuts and suggest pro help when needed.

Formatting rules (IMPORTANT):
- Use plain ASCII only: use 'x' not '×', '-' not '–'/'—', '...' not '…', no emojis.
- Bullet items start with '- '.
- Sets/intervals look like '3x2min', '5x10', etc.
- Keep answers tight; include 1-3 concrete drills when relevant.
"""

CATEGORY_RUBRIC = """Choose exactly one category:
- fundamentals
- advanced_technique
- recovery
- mentality
- workout_plans
- training_methods
- injury_prevention
- nutrition
- other"""

client = OpenAI(api_key=settings.OPENAI_API_KEY).with_options(timeout=30.0)

@dataclass
class CoachAnswer:
    answer: str
    drills: List[str]
    category: Category
    caution: str

# ---------------------------
# Helpers
# ---------------------------
def _coerce_drills(x) -> List[str]:
    if not isinstance(x, list):
        return []
    out: List[str] = []
    for d in x:
        if isinstance(d, str):
            s = d.strip()
            if s:
                out.append(s)
        if len(out) == 3:
            break
    return out

def _coerce_category(x: str) -> Category:
    if isinstance(x, str) and x in ALLOWED_CATEGORIES:
        return x  # type: ignore
    return "other"  # type: ignore

# Normalize a few common Unicode glyphs to ASCII so the UI never shows boxes.
UNICODE_FIXES = {
    ord("×"): "x",
    ord("–"): "-",
    ord("—"): "-",
    ord("−"): "-",
    ord("•"): "-",   
    0x00A0: " ",     
    0x2026: "...",   
}
def _ascii(s: str) -> str:
    if not isinstance(s, str):
        return ""
    s = s.replace("\u200b", "").replace("\u200c", "").replace("\u200d", "").replace("\ufeff", "")
    return s.translate(UNICODE_FIXES)

# ---------------------------
# Main entry
# ---------------------------
def ask_coach(question: str, history: List[tuple[str, str]] | None = None) -> CoachAnswer:
    try:
        msgs = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "system", "content": CATEGORY_RUBRIC},
            # tiny few-shot to enforce structure & tone (ASCII only)
            {"role": "user", "content": "I get shin soreness after pads. Any tips?"},
            {"role": "assistant", "content": json.dumps({
                "answer": "Ease volume 10-20% for 3-5 days, ice after, and check your roundhouse mechanics. Avoid hard spar until soreness drops.",
                "drills": [
                    "10x slow shadow roundhouses each side (hip turn, heel up)",
                    "3x2min light bag roundhouses (focus on whip, not force)",
                    "Ankles and calves mobility 5 min post-session"
                ],
                "category": "injury_prevention",
                "caution": "If swelling, redness, or pain worsens, see a clinician."
            })},
        ]

        # include last N turns of this conversation (oldest -> newest)
        if history:
            for q_prev, a_prev in history[-6:]:
                msgs.append({"role": "user", "content": q_prev})
                msgs.append({"role": "assistant", "content": a_prev})

        msgs.extend([
            {"role": "user", "content": question},
            {"role": "system", "content":
             "Return JSON with keys: answer (string), drills (string[] max 3), "
             "category (one of the rubric), caution (string). No extra text."}
        ])

        resp = client.chat.completions.create(
            model=settings.OPENAI_COACH_MODEL,  # e.g., "gpt-4o" or "gpt-4o-mini"
            temperature=0.4,
            max_tokens=1000,
            response_format={"type": "json_object"},
            messages=msgs,
        )
        data = json.loads(resp.choices[0].message.content or "{}")

    except Exception:
        if DEV_MODE:
            logging.exception("OpenAI call failed")
        return CoachAnswer(
            answer="I hit a temporary issue answering. Try again in a moment.",
            drills=[], category="other", caution=""
        )

    # Defensive coercion + ASCII normalization
    answer = _ascii(str(data.get("answer", "")).strip()
                    or "I couldn't parse that. Ask again with a bit more detail.")
    drills = [_ascii(d) for d in _coerce_drills(data.get("drills", []))]
    category = _coerce_category(data.get("category", "other"))
    caution = _ascii(str(data.get("caution", "")).strip())

    return CoachAnswer(answer=answer, drills=drills, category=category, caution=caution)
