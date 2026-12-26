"""bol-ke-kar — speak a task in Hinglish, get it broken down + nagged by voice.
Sarvam Year-End Hackathon, Stop Procrastinating track.
Usage:
  SARVAM_API_KEY=... python main.py --text "kal subah gym jaana hai, phir DSA ke 5 questions"
  SARVAM_API_KEY=... python main.py --audio task.wav
  SARVAM_API_KEY=... python main.py --text "..." --nag-every 10 --max-nags 5
    # re-nag every 10 minutes, roast escalating each time, until you press
    # Enter / type "done" or max-nags is hit
"""
import argparse, json, os, select, sys, time
# Get your Sarvam AI API subscription key here: https://indus.sarvam.ai/key-management?ref=docs
from sarvamai import SarvamAI
from sarvamai.play import save

client = SarvamAI(api_subscription_key=os.getenv("SARVAM_API_KEY"))

SYSTEM = """You break a spoken task into an anti-procrastination plan.
Reply ONLY with JSON: {"task": str, "first_step_2min": str,
"steps": [{"title": str, "minutes": int}], "nag_hi": str}
nag_hi: one short, funny, loving roast in Hindi (Devanagari script) that
calls out delaying this exact task. Max 4 steps. Total under 3 hours."""

# Roast intensity per escalation level (1 = gentle nudge, 5 = full mummy mode).
ESCALATION = [
    "gentle, loving nudge — like a friend checking in",
    "teasing — point out they are still scrolling instead of starting",
    "stern — name the exact first 2-minute step they keep avoiding",
    "dramatic disappointment — full desi-parent energy, still funny, never cruel",
    "final warning — maximum roast, zero mercy, but still loving underneath",
]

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

def escalate_nag(p: dict, level: int, total: int) -> str:
    """Generate a Hindi roast at escalation `level` (1..total) for plan `p`."""
    tone = ESCALATION[min(level, len(ESCALATION)) - 1]
    try:
        r = client.chat.completions(
            model="sarvam-105b-conversations",
            messages=[
                {"role": "system", "content":
                 "You write ONE short Hindi roast line (Devanagari script, "
                 "max 2 sentences) nagging someone to start a task they keep "
                 "delaying. Funny, never abusive. Reply with the line only."},
                {"role": "user", "content":
                 f"Task: {p['task']}\nFirst 2-minute step: {p['first_step_2min']}\n"
                 f"This is nag {level} of {total}. Tone: {tone}."},
            ],
            reasoning_effort=None, temperature=0.8, max_tokens=200,
        )
        line = r.choices[0].message.content.strip()
        if line:
            return line
    except Exception as e:  # LLM hiccup should never kill the nag loop
        print(f"[escalate fallback: {e}]")
    return (f"नाग {level}: {p['task']} अभी भी शुरू नहीं हुआ? "
            f"बस दो मिनट — {p['first_step_2min']}")

def wait_or_done(seconds: float) -> bool:
    """Wait `seconds`; return True early if user presses Enter / types done."""
    print(f"[next nag in {seconds:g}s — press Enter or type 'done' when started]")
    deadline = time.monotonic() + seconds
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return False
        try:
            ready, _, _ = select.select([sys.stdin], [], [], min(remaining, 0.5))
        except (ValueError, OSError):  # stdin not selectable (e.g. piped/closed)
            time.sleep(remaining)
            return False
        if ready:
            line = sys.stdin.readline()
            if line == "" or line.strip().lower() in ("", "done"):
                return True
            print("[not 'done' — nagging continues]")

def nag_loop(p: dict, every_minutes: float, max_nags: int) -> int:
    """Re-nag with escalating roasts until done/max. Returns nags sent."""
    sent = 0
    for level in range(1, max_nags + 1):
        if wait_or_done(every_minutes * 60):
            print("started. nagging stopped. proud of you, now actually do it.")
            break
        text = escalate_nag(p, level, max_nags)
        print(f"[nag {level}/{max_nags}] {text}")
        print("nag saved:", nag(text, out=f"nag_{level}.wav"))
        sent += 1
    else:
        print(f"max nags ({max_nags}) reached. you're on your own now.")
    return sent

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--text"); ap.add_argument("--audio")
    ap.add_argument("--nag-every", type=float, default=0, metavar="MINUTES",
                    help="re-nag every N minutes with escalating roast (0 = off)")
    ap.add_argument("--max-nags", type=int, default=5,
                    help="stop after N escalation nags (default 5)")
    a = ap.parse_args()
    if not os.getenv("SARVAM_API_KEY"):
        sys.exit("set SARVAM_API_KEY first (never commit it)")
    if a.nag_every < 0 or a.max_nags < 1:
        sys.exit("--nag-every must be >= 0 and --max-nags >= 1")
    spoken = transcribe(a.audio) if a.audio else (a.text or input("bol: "))
    p = plan(spoken)
    print(json.dumps(p, ensure_ascii=False, indent=2))
    print("nag saved:", nag(p["nag_hi"]))
    if a.nag_every > 0:
        nag_loop(p, a.nag_every, a.max_nags)
