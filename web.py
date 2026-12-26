"""bol-ke-kar web UI — mic/text in, plan cards + Hindi nag out.
Stdlib only (http.server + urllib); talks to Sarvam REST directly so the
only dependency stays the API key. Key from SARVAM_API_KEY env only.
Usage:
  SARVAM_API_KEY=... python web.py        # http://localhost:8000
  PORT=9000 SARVAM_API_KEY=... python web.py
"""
import base64, json, os, sys, urllib.error, urllib.request, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

API = "https://api.sarvam.ai"
SYSTEM = """You break a spoken task into an anti-procrastination plan.
Reply ONLY with JSON: {"task": str, "first_step_2min": str,
"steps": [{"title": str, "minutes": int}], "nag_hi": str}
nag_hi: one short, funny, loving roast in Hindi (Devanagari script) that
calls out delaying this exact task. Max 4 steps. Total under 3 hours."""

def _key() -> str:
    key = os.getenv("SARVAM_API_KEY")
    if not key:
        raise RuntimeError("set SARVAM_API_KEY first (never commit it)")
    return key

def _post_json(path: str, body: dict) -> dict:
    req = urllib.request.Request(
        API + path, data=json.dumps(body).encode(), method="POST",
        headers={"Content-Type": "application/json",
                 "api-subscription-key": _key()})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.loads(r.read())

def transcribe(audio: bytes, content_type: str) -> str:
    """Saaras v4 codemix STT via multipart upload."""
    ext = "webm" if "webm" in content_type else "wav" if "wav" in content_type else "ogg"
    boundary = uuid.uuid4().hex
    parts = []
    for name, value in (("model", "saaras:v4"), ("mode", "codemix")):
        parts.append(f"--{boundary}\r\nContent-Disposition: form-data; "
                     f'name="{name}"\r\n\r\n{value}\r\n'.encode())
    parts.append(f"--{boundary}\r\nContent-Disposition: form-data; "
                 f'name="file"; filename="task.{ext}"\r\n'
                 f"Content-Type: {content_type}\r\n\r\n".encode()
                 + audio + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    req = urllib.request.Request(
        API + "/speech-to-text", data=b"".join(parts), method="POST",
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}",
                 "api-subscription-key": _key()})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.loads(r.read())["transcript"]

def make_plan(text: str) -> dict:
    resp = _post_json("/v1/chat/completions", {
        "model": "sarvam-105b-conversations",
        "messages": [{"role": "system", "content": SYSTEM},
                     {"role": "user", "content": text}],
        "temperature": 0.4, "max_tokens": 800,
        "response_format": {"type": "json_object"},
    })
    return json.loads(resp["choices"][0]["message"]["content"])

def nag_audio_b64(text_hi: str) -> str:
    resp = _post_json("/text-to-speech", {
        "text": text_hi, "target_language_code": "hi-IN",
        "model": os.getenv("SARVAM_TTS_MODEL", "bulbul:v3"),
    })
    audios = resp.get("audios") or []
    if not audios:
        raise RuntimeError("TTS returned no audio")
    return audios[0]  # already base64 wav

def run(text: str) -> dict:
    p = make_plan(text)
    return {"heard": text, "plan": p, "nag_audio_b64": nag_audio_b64(p["nag_hi"])}

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>bol-ke-kar — bol, phir kar</title>
<style>
  :root{--paper:#faf8f3;--ink:#16130e;--muted:#6f6a5e;--line:#16130e;--accent:#b3401e}
  *{box-sizing:border-box} body{margin:0;background:var(--paper);color:var(--ink);
    font-family:Georgia,'Times New Roman',serif}
  main{max-width:760px;margin:0 auto;padding:48px 20px 80px}
  .tag{font-family:ui-monospace,Menlo,monospace;font-size:11px;letter-spacing:.18em;
    text-transform:uppercase;color:var(--muted)}
  h1{font-size:64px;line-height:.95;margin:10px 0 6px;font-weight:400}
  h1 em{color:var(--accent)}
  .sub{font-size:19px;color:var(--muted);margin:0 0 36px}
  .box{border:1px solid var(--line);padding:20px;background:#fff}
  textarea{width:100%;border:0;outline:0;resize:vertical;min-height:64px;
    font:inherit;font-size:20px;background:transparent;color:var(--ink)}
  .row{display:flex;gap:12px;margin-top:16px;flex-wrap:wrap}
  button{font-family:ui-monospace,Menlo,monospace;font-size:13px;letter-spacing:.08em;
    text-transform:uppercase;padding:12px 20px;border:1px solid var(--line);
    background:var(--ink);color:var(--paper);cursor:pointer}
  button.ghost{background:transparent;color:var(--ink)}
  button.rec{background:var(--accent);border-color:var(--accent);color:#fff}
  button:disabled{opacity:.45;cursor:wait}
  #status{font-family:ui-monospace,Menlo,monospace;font-size:12px;color:var(--muted);
    margin-top:14px;min-height:16px}
  #result{margin-top:40px;display:none}
  .heard{font-style:italic;color:var(--muted);font-size:18px}
  .first{border:1px solid var(--line);border-left:6px solid var(--accent);
    padding:20px;background:#fff;margin:20px 0}
  .first .big{font-size:26px;line-height:1.3;margin-top:6px}
  .cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px}
  .card{border:1px solid var(--line);padding:16px;background:#fff}
  .card .mins{font-family:ui-monospace,Menlo,monospace;font-size:28px}
  .card .title{margin-top:8px;font-size:16px;line-height:1.4}
  .nag{margin-top:28px;border-top:1px solid var(--line);padding-top:20px}
  .nag .line{font-size:24px;line-height:1.45}
  audio{width:100%;margin-top:14px}
  footer{margin-top:56px;border-top:1px solid var(--line);padding-top:14px}
</style></head><body><main>
  <div class="tag">Sarvam Year-End Hackathon · Stop Procrastinating</div>
  <h1>bol-ke-<em>kar</em></h1>
  <p class="sub">Speak the task you're avoiding, in Hinglish, the way you'd
  actually say it. Get a 2-minute first step — and nagged back in Hindi.</p>
  <div class="box">
    <textarea id="text" placeholder="yaar kal presentation hai aur slides abhi tak start nahi ki"></textarea>
    <div class="row">
      <button id="go">Break it down</button>
      <button id="mic" class="ghost">● Record instead</button>
    </div>
    <div id="status"></div>
  </div>
  <section id="result">
    <div class="tag">Heard</div>
    <p class="heard" id="heard"></p>
    <div class="first"><div class="tag">First step · 2 minutes</div>
      <div class="big" id="first"></div></div>
    <div class="tag" style="margin-bottom:12px">Then, in order</div>
    <div class="cards" id="cards"></div>
    <div class="nag"><div class="tag">The nag</div>
      <p class="line" id="nagline"></p>
      <audio id="player" controls></audio></div>
  </section>
  <footer class="tag">Saaras v4 codemix → sarvam-105b → Bulbul v3 · voice in, voice out, zero forms</footer>
</main>
<script>
const $ = id => document.getElementById(id);
function status(s){ $("status").textContent = s; }
function show(d){
  $("heard").textContent = "\\u201C" + d.heard + "\\u201D";
  $("first").textContent = d.plan.first_step_2min;
  $("cards").innerHTML = d.plan.steps.map(s =>
    `<div class="card"><div class="mins">${s.minutes}<small> min</small></div>
     <div class="title"></div></div>`).join("");
  [...$("cards").querySelectorAll(".title")].forEach((el,i)=>el.textContent=d.plan.steps[i].title);
  $("nagline").textContent = d.plan.nag_hi;
  $("player").src = "data:audio/wav;base64," + d.nag_audio_b64;
  $("result").style.display = "block";
  $("player").play().catch(()=>{});
  status("done. now start the 2-minute step.");
}
async function send(url, opts){
  $("go").disabled = $("mic").disabled = true; status("thinking… nag incoming");
  try{
    const r = await fetch(url, opts);
    const d = await r.json();
    if(!r.ok) throw new Error(d.error || r.status);
    show(d);
  }catch(e){ status("error: " + e.message); }
  $("go").disabled = $("mic").disabled = false;
}
$("go").onclick = () => {
  const text = $("text").value.trim();
  if(!text) return status("bol toh sahi — type something first");
  send("/api/plan", {method:"POST", headers:{"Content-Type":"application/json"},
                     body: JSON.stringify({text})});
};
let rec = null, chunks = [];
$("mic").onclick = async () => {
  if(rec && rec.state === "recording"){ rec.stop(); return; }
  try{
    const stream = await navigator.mediaDevices.getUserMedia({audio:true});
    rec = new MediaRecorder(stream); chunks = [];
    rec.ondataavailable = e => chunks.push(e.data);
    rec.onstop = () => {
      stream.getTracks().forEach(t=>t.stop());
      $("mic").textContent = "● Record instead"; $("mic").classList.remove("rec");
      const blob = new Blob(chunks, {type: rec.mimeType || "audio/webm"});
      send("/api/plan-audio", {method:"POST",
        headers:{"Content-Type": blob.type}, body: blob});
    };
    rec.start();
    $("mic").textContent = "■ Stop"; $("mic").classList.add("rec");
    status("recording… bol de jo avoid kar raha hai");
  }catch(e){ status("mic error: " + e.message); }
};
</script></body></html>"""

class Handler(BaseHTTPRequestHandler):
    def _json(self, code: int, obj: dict):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path not in ("/", "/index.html"):
            return self._json(404, {"error": "not found"})
        body = PAGE.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b""
            if self.path == "/api/plan":
                text = (json.loads(raw or b"{}").get("text") or "").strip()
                if not text:
                    return self._json(400, {"error": "text is empty"})
                return self._json(200, run(text))
            if self.path == "/api/plan-audio":
                if not raw:
                    return self._json(400, {"error": "no audio received"})
                heard = transcribe(raw, self.headers.get("Content-Type", "audio/webm"))
                return self._json(200, run(heard))
            return self._json(404, {"error": "not found"})
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")[:300]
            return self._json(502, {"error": f"Sarvam API {e.code}: {detail}"})
        except Exception as e:
            return self._json(500, {"error": str(e)})

    def log_message(self, fmt, *args):
        print(f"[{self.command} {self.path}]", fmt % args)

if __name__ == "__main__":
    if not os.getenv("SARVAM_API_KEY"):
        print("warning: SARVAM_API_KEY not set — page loads, API calls will fail",
              file=sys.stderr)
    port = int(os.getenv("PORT", "8000"))
    print(f"bol-ke-kar web UI on http://localhost:{port}")
    ThreadingHTTPServer(("", port), Handler).serve_forever()
