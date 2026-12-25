"""PARCO voice helper: runs Maya Research's Veena voice (Hindi, English, Hinglish) on this laptop's NVIDIA GPU.

The reel window talks to it at http://localhost:8123. Nothing is uploaded.

One-time setup (Command Prompt, in the project folder):
    py -3.11 -m venv .venv-voice
    .venv-voice\\Scripts\\activate
    pip install torch --index-url https://download.pytorch.org/whl/cu126
    pip install transformers accelerate bitsandbytes snac

Every time:
    .venv-voice\\Scripts\\python tools\\voice_server.py
    then in the reel window choose "Maya on this laptop (GPU)".

The first start downloads the model (several GB). It loads in 4-bit, so about 6 GB of GPU memory is a sensible minimum.
Without a GPU, start it with --no-maya: it then only passes Sarvam requests on, for browsers that Sarvam does not accept directly.

Endpoints:  GET /health   POST /tts {text, lang, speaker} -> audio/wav   POST /sarvam (same body and key header as Sarvam)
Model: https://huggingface.co/maya-research/Veena (Apache 2.0)
"""
import argparse
import io
import json
import re
import sys
import threading
import urllib.error
import urllib.request
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MODEL = "maya-research/Veena"
SPEAKERS = ("kavya", "agastya", "maitri", "vinaya")
# special tokens from the Veena model card
SPEECH_START, SPEECH_END = 128257, 128258
HUMAN_START, HUMAN_END = 128259, 128260
AI_START, AI_END = 128261, 128262
AUDIO_BASE = 128266
RATE = 24000
# only the studio may call this helper from a browser
ORIGINS = re.compile(r"^(https://sneh2909\.github\.io|http://(localhost|127\.0\.0\.1)(:\d+)?)$")
MAX_BODY = 20_000


def split_codes(tokens):
    """Veena writes 7 audio tokens per frame; SNAC wants them as three layers (1 + 2 + 4 per frame)."""
    codes = [t for t in tokens if AUDIO_BASE <= t < AUDIO_BASE + 7 * 4096]
    codes = codes[: len(codes) // 7 * 7]
    if not codes:
        raise ValueError("the model returned no audio")
    layers = ([], [], [])
    for i in range(0, len(codes), 7):
        f = [codes[i + k] - AUDIO_BASE - k * 4096 for k in range(7)]
        if any(not 0 <= v < 4096 for v in f):
            continue  # a damaged frame: skip 85 ms instead of failing the whole line
        layers[0].append(f[0])
        layers[1].extend((f[1], f[4]))
        layers[2].extend((f[2], f[3], f[5], f[6]))
    if not layers[0]:
        raise ValueError("the model returned no usable audio")
    return layers


def to_wav(samples):
    """floats -1..1 -> 16-bit mono WAV bytes"""
    import array

    pcm = array.array("h", (int(max(-1.0, min(1.0, s)) * 32767) for s in samples))
    if sys.byteorder == "big":
        pcm.byteswap()
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(pcm.tobytes())
    return buf.getvalue()


class Maya:
    def __init__(self):
        import torch
        from snac import SNAC
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

        if not torch.cuda.is_available():
            raise SystemExit("No NVIDIA GPU found by PyTorch. Install the CUDA build of torch (see the top of this file), or start with --no-maya.")
        print(f"GPU: {torch.cuda.get_device_name(0)}, {torch.cuda.get_device_properties(0).total_memory / 1e9:.1f} GB")
        self.torch, self.lock = torch, threading.Lock()
        quant = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.bfloat16, bnb_4bit_use_double_quant=True)
        self.tok = AutoTokenizer.from_pretrained(MODEL)
        self.lm = AutoModelForCausalLM.from_pretrained(MODEL, quantization_config=quant, device_map="auto")
        self.snac = SNAC.from_pretrained("hubertsiuzdak/snac_24khz").eval().cuda()

    def say(self, text, speaker):
        t = self.torch
        ids = self.tok.encode(f"<spk_{speaker}> {text}", add_special_tokens=False)
        prompt = t.tensor([[HUMAN_START, *ids, HUMAN_END, AI_START, SPEECH_START]], device=self.lm.device)
        limit = min(int(len(text) * 1.3) * 7 + 21, 1400)
        with self.lock, t.inference_mode():
            out = self.lm.generate(prompt, attention_mask=t.ones_like(prompt), max_new_tokens=limit, do_sample=True, temperature=0.4, top_p=0.9,
                                   repetition_penalty=1.05, pad_token_id=self.tok.pad_token_id or AI_END, eos_token_id=[SPEECH_END, AI_END])
            layers = split_codes(out[0][prompt.shape[1]:].tolist())
            audio = self.snac.decode([t.tensor([x], dtype=t.int32, device="cuda") for x in layers])
        return to_wav(audio.squeeze().clamp(-1, 1).float().cpu().tolist())


class Handler(BaseHTTPRequestHandler):
    maya = None

    def _allowed(self):
        o = self.headers.get("Origin")
        return o is None or bool(ORIGINS.match(o))

    def _send(self, code, body, kind="application/json"):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        o = self.headers.get("Origin")
        if o and ORIGINS.match(o):
            self.send_header("Access-Control-Allow-Origin", o)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Headers", "content-type, api-subscription-key")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self._send(200 if self._allowed() else 403, {})

    def do_GET(self):
        self._send(200, {"ok": True, "maya": self.maya is not None}) if self.path == "/health" else self._send(404, {"message": "not found"})

    def do_POST(self):
        if not self._allowed():
            return self._send(403, {"message": "this page may not use the voice helper"})
        n = int(self.headers.get("Content-Length") or 0)
        if not 0 < n <= MAX_BODY:
            return self._send(413, {"message": "text too long"})
        raw = self.rfile.read(n)
        try:
            if self.path == "/tts":
                if self.maya is None:
                    return self._send(503, {"message": "started with --no-maya"})
                q = json.loads(raw)
                text = str(q.get("text", "")).strip()[:600]
                spk = q.get("speaker") if q.get("speaker") in SPEAKERS else "kavya"
                if not text:
                    return self._send(400, {"message": "no text"})
                return self._send(200, self.maya.say(text, spk), "audio/wav")
            if self.path == "/sarvam":
                req = urllib.request.Request("https://api.sarvam.ai/text-to-speech", data=raw, method="POST", headers={
                    "content-type": "application/json", "api-subscription-key": self.headers.get("api-subscription-key", "")})
                try:
                    with urllib.request.urlopen(req, timeout=60) as r:
                        return self._send(r.status, r.read())
                except urllib.error.HTTPError as e:
                    return self._send(e.code, e.read())
            self._send(404, {"message": "not found"})
        except Exception as e:  # report to the page, keep the helper running
            self._send(500, {"message": f"{type(e).__name__}: {e}"})

    def log_message(self, fmt, *args):  # never prints headers, so keys stay out of the console
        print(fmt % args)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="PARCO voice helper")
    ap.add_argument("--port", type=int, default=8123)
    ap.add_argument("--no-maya", action="store_true", help="only pass Sarvam requests on")
    a = ap.parse_args()
    if not a.no_maya:
        Handler.maya = Maya()
    print(f"Voice helper ready at http://localhost:{a.port}  (Ctrl+C to stop)")
    ThreadingHTTPServer(("127.0.0.1", a.port), Handler).serve_forever()
