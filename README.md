# bol-ke-kar
Speak a task in Hindi/Hinglish. It breaks it down, schedules it, and nags
you by voice until it's done.

Built for the Sarvam Year-End Hackathon (25–30 Dec 2026), Stop
Procrastinating track. Uses Sarvam speech-to-text, LLM, and Sarvam's
latest TTS model. Public repo, daily commits.

## Run
```bash
pip install sarvamai
export SARVAM_API_KEY=...   # from Indus, never commit
python main.py --text "kal subah gym jaana hai, phir DSA ke 5 questions"
python main.py --audio task.wav
```
