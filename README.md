# bol-ke-kar

Speak a task you're avoiding, in Hinglish, the way you'd actually say it —
*"yaar kal presentation hai aur slides abhi tak start nahi ki."*
bol-ke-kar breaks it into a **2-minute first step** plus ≤4 timed steps,
then **nags you back out loud in Hindi** until you start.

Todo apps fail procrastinators because typing a task into a list is itself
the thing being avoided. Voice in, voice out, zero forms.

Built for the **Sarvam Year-End Hackathon** (25–30 Dec 2026),
**Stop Procrastinating** track.

## Features

- **Hinglish voice/text in** — code-switched speech understood as-is
- **Anti-procrastination plan** — one 2-minute first step, then ≤4 timed steps
- **Hindi nag, spoken back** — a short, loving roast about *your* exact task
- **Nag escalation** — re-nags on a timer, roast getting progressively
  sterner (gentle nudge → full desi-parent energy), stops the moment you
  press Enter / type `done`
- **Web UI** — mic record or type, plan cards, nag plays in the browser

## Architecture

```
Hinglish audio ──► Saaras v4 (codemix STT) ──► transcript
transcript/text ─► sarvam-105b-conversations ─► JSON plan
                   {task, first_step_2min, steps[], nag_hi}
nag_hi ──────────► Bulbul v3 (hi-IN TTS) ─────► nag.wav / browser audio
```

Three Sarvam products, all in the core loop. The API key is read from the
`SARVAM_API_KEY` environment variable only — never committed.

## Run — CLI

```bash
pip install sarvamai
export SARVAM_API_KEY=...   # from https://indus.sarvam.ai/key-management

# text in
python main.py --text "kal subah gym jaana hai, phir DSA ke 5 questions"

# voice in
python main.py --audio task.wav

# with nag escalation: re-nag every 10 min, up to 5 times,
# Enter / "done" stops it
python main.py --text "yaar kal presentation hai aur slides abhi tak start nahi ki" \
  --nag-every 10 --max-nags 5
```

Output: the JSON plan printed, first nag saved as `nag.wav`, escalation
nags as `nag_1.wav`, `nag_2.wav`, …

## Run — Web UI

Stdlib only, no extra dependencies:

```bash
export SARVAM_API_KEY=...
python web.py               # http://localhost:8000  (PORT=9000 to change)
```

Type or hit **Record**, speak in Hinglish, get plan cards and the nag
played back in the page.

## Files

| File | What |
|---|---|
| `main.py` | CLI: transcribe → plan → nag (+ escalation loop) |
| `web.py` | Single-file web UI (stdlib `http.server`, Sarvam REST) |
| `requirements.txt` | `sarvamai` (CLI only; web UI needs nothing) |

## Status

Live loop verified end-to-end (plan + Hindi nag audio) during the
hackathon build week. Daily commits, public repo.
