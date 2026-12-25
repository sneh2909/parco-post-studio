"""Voice helper: token layout, WAV output, who may call it. No GPU or model needed."""
import importlib.util
import io
import json
import threading
import urllib.error
import urllib.request
import wave
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("voice_server", Path(__file__).resolve().parent.parent / "tools" / "voice_server.py")
vs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vs)


def test_split_codes_puts_every_token_in_its_layer():
    frame = [vs.AUDIO_BASE + k * 4096 + (k + 1) for k in range(7)]
    assert vs.split_codes([5, *frame, *frame, vs.SPEECH_END]) == ([1, 1], [2, 5, 2, 5], [3, 4, 6, 7, 3, 4, 6, 7])
    with pytest.raises(ValueError):
        vs.split_codes([1, 2, 3])


def test_wav_is_24khz_mono():
    with wave.open(io.BytesIO(vs.to_wav([0.0, 1.5, -1.5]))) as w:
        assert (w.getframerate(), w.getnchannels(), w.getnframes()) == (24000, 1, 3)


@pytest.fixture
def server():
    class Fake:
        def say(self, text, speaker):
            return vs.to_wav([0.0] * 10)

    vs.Handler.maya = Fake()
    srv = ThreadingHTTPServer(("127.0.0.1", 0), vs.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def call(url, body, origin):
    r = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"content-type": "application/json", "Origin": origin})
    return urllib.request.urlopen(r)


def test_only_the_studio_may_call_it(server):
    ok = call(server + "/tts", {"text": "नमस्ते", "speaker": "kavya"}, "https://sneh2909.github.io")
    assert ok.headers["Content-Type"] == "audio/wav" and ok.headers["Access-Control-Allow-Origin"] == "https://sneh2909.github.io"
    with pytest.raises(urllib.error.HTTPError) as e:
        call(server + "/tts", {"text": "x"}, "https://example.com")
    assert e.value.code == 403
