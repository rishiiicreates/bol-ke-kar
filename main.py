"""bol-ke-kar — speak a task in Hinglish, get it broken down + nagged by voice.
Sarvam Year-End Hackathon, Stop Procrastinating track.
Usage:
  SARVAM_API_KEY=... python main.py --text "kal subah gym jaana hai, phir DSA ke 5 questions"
  SARVAM_API_KEY=... python main.py --audio task.wav
"""
import argparse, json, os, sys
# Get your Sarvam AI API subscription key here: https://indus.sarvam.ai/key-management?ref=docs
from sarvamai import SarvamAI
from sarvamai.play import save

client = SarvamAI(api_subscription_key=os.getenv("SARVAM_API_KEY"))

SYSTEM = """You break a spoken task into an anti-procrastination plan.
Reply ONLY with JSON: {"task": str, "first_step_2min": str,
"steps": [{"title": str, "minutes": int}], "nag_hi": str}
nag_hi: one short, funny, loving roast in Hindi (Devanagari script) that
calls out delaying this exact task. Max 4 steps. Total under 3 hours."""

def transcribe(path: str) -> str:
    with open(path, "rb") as f:
        r = client.speech_to_text.transcribe(file=f, model="saaras:v4", mode="codemix")
    print(f"[heard:{r.language_code}] {r.transcript}")
    return r.transcript

def plan(text: str) -> dict:
    r = client.chat.completions(
        model="sarvam-105b-conversations",
        messages=[{"role": "system", "content": SYSTEM},
                  {"role": "user", "content": text}],
        reasoning_effort=None, temperature=0.4, max_tokens=800,
        response_format={"type": "json_object"},
    )
    return json.loads(r.choices[0].message.content)

def nag(text_hi: str, out: str = "nag.wav") -> str:
    audio = client.text_to_speech.convert(
        text=text_hi, language_code="hi-IN",
        model=os.getenv("SARVAM_TTS_MODEL", "bulbul:v3"),
    )
    save(audio, out)
    return out

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--text"); ap.add_argument("--audio")
    a = ap.parse_args()
    if not os.getenv("SARVAM_API_KEY"):
        sys.exit("set SARVAM_API_KEY first (never commit it)")
    spoken = transcribe(a.audio) if a.audio else (a.text or input("bol: "))
    p = plan(spoken)
    print(json.dumps(p, ensure_ascii=False, indent=2))
    print("nag saved:", nag(p["nag_hi"]))
