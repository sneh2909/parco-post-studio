"""Make a finished post, WhatsApp Status picture, caption and reel from one small JSON file, without opening the app.

    python tools/make_reel.py job.json            # everything
    python tools/make_reel.py job.json --preview  # pictures + five stills of the reel, no video (fast)

A reel without any AI: leave out "scenes" (or use a real photo or phone clip) and set "voice" to "none" or to a person's own recording.
Reels with an AI person or an AI voice need Instagram's AI label switched on when posting.

It drives the real app (Easy mode + reels.js) in a hidden Chromium, so the result is the same as pressing the buttons.
Paths in the job file are relative to that file. Only "name" and "photos" are needed:

{
  "name": "Water Pump", "photos": ["pump.png"], "photo_names": ["Top View"],
  "make": "NASCO", "engine": "Self Loading Mixer", "part": "", "fit": "Ajax, Fiori", "line": "Built to keep mixers moving",
  "series": "drumroll",             overhaul (Monday) | pumpup (Wednesday, Dowty) | drumroll (Friday, NASCO) | bharosa
  "logo": "dowty.png",              brand logo; NASCO is built in
  "template": "srDrum", "look": "sash", "theme": "gold",      optional; otherwise a fitting design is picked
  "lang": "Hindi", "mood": "drive", "background": 0, "variant": 0,        0, 1, 2 ...: other question, wording and close; never use the same one twice in a row for a part
  "script": {"hook": "...", "reveal": "...", "detail": "...", "feats": "...", "cta": "..."},   optional; shown as subtitles
  "voice": "voice.mp3",             one take of the whole script (cut at the pauses), or {"hook": "a.mp3", ...}, or "none"
  "scenes": {"hook": "site.jpg", "feats": "clip.mp4"},        people / site photos or clips behind the words
  "ai_scenes": false,               true writes a small "AI-made scene" on those scenes (off: the owner does not want it on screen)
  "out": "out"
}

Needs: pip install playwright numpy && python -m playwright install chromium, ffmpeg, and npm when the CDN is blocked.
"""
import base64
import functools
import http.server
import json
import mimetypes
import re
import shutil
import socketserver
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = Path.home() / ".cache" / "parco-npm"
LINES = ["hook", "reveal", "detail", "feats", "cta"]


def run(*a):
    return subprocess.run([str(x) for x in a], capture_output=True, text=True, check=True)


def data_url(p):
    p = Path(p)
    if not p.exists():
        sys.exit(f"File not found: {p}")
    return f"data:{mimetypes.guess_type(p.name)[0] or 'application/octet-stream'};base64,{base64.b64encode(p.read_bytes()).decode()}"


def serve():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT)))
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{srv.server_address[1]}/"


def npm_file(url):
    """The cut-out model runtime comes from jsDelivr. Where that is blocked, the same package comes from npm."""
    m = re.match(r"https://cdn\.jsdelivr\.net/npm/((?:@[^/]+/)?[^@/]+)@([^/]+)/(.+?)(?:\?.*)?$", url)
    if not m:
        return None
    name, ver, path = m.groups()
    d = CACHE / f"{name.replace('/', '_')}-{ver}"
    if not (d / "node_modules" / name).exists() and shutil.which("npm"):
        d.mkdir(parents=True, exist_ok=True)
        subprocess.run(["npm", "install", "--prefix", str(d), "--ignore-scripts", "--no-audit", "--no-fund", f"{name}@{ver}"], capture_output=True)
    f = d / "node_modules" / name / path
    return f if f.exists() else None


def cdn(route):
    try:
        r = route.fetch(timeout=15000)
        if r.ok:
            return route.fulfill(response=r)
    except Exception:
        pass
    f = npm_file(route.request.url)
    if not f:
        return route.abort()
    route.fulfill(status=200, path=str(f), headers={"access-control-allow-origin": "*", "content-type": "application/wasm" if f.suffix == ".wasm" else "text/javascript"})


FONTS = """anton archivo-black barlow barlow-condensed bebas-neue caveat chakra-petch cinzel exo-2 fjalla-one kanit kaushan-script montserrat mukta
noto-sans-devanagari noto-sans-gujarati oswald playfair-display poppins rajdhani roboto russo-one saira-condensed teko""".split()


def fonts():
    """The app loads Google Fonts. Where they are blocked (a cloud workspace), install the same fonts from npm once."""
    if not shutil.which("fc-list"):
        return
    have = subprocess.run(["fc-list", ":", "family"], capture_output=True, text=True).stdout.lower().replace(" ", "")
    if all(f.replace("-", "") in have for f in FONTS):
        return
    try:
        urllib.request.urlopen("https://fonts.googleapis.com/css2?family=Anton", timeout=8)
        return
    except Exception:
        pass
    print("installing fonts…", flush=True)
    d, dst = CACHE / "fonts", Path.home() / ".fonts" / "parco"
    d.mkdir(parents=True, exist_ok=True)
    dst.mkdir(parents=True, exist_ok=True)
    subprocess.run(["npm", "install", "--prefix", str(d), "--ignore-scripts", "--no-audit", "--no-fund", *[f"@expo-google-fonts/{f}" for f in FONTS]], capture_output=True)
    n = 0
    for f in (d / "node_modules" / "@expo-google-fonts").rglob("*.ttf"):
        shutil.copy(f, dst / f.name)
        n += 1
    subprocess.run(["fc-cache", "-f"])
    if not n:
        sys.exit("Fonts could not be installed, so the design would look wrong.")


def length(p):
    return float(run("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p).stdout)


def cut_points(silences, weights, dur):
    """Pick one pause per line break: near where the text says it should be, and preferably a long pause."""
    total, want, s = sum(weights), [], 0
    for w in weights[:-1]:
        s += w
        want.append(dur * s / total)
    best = {(-1, -1): (0, [])}
    for k, t in enumerate(want):
        nxt = {}
        for (_, last), (cost, path) in best.items():
            for i in range(last + 1, len(silences)):
                a, b = silences[i]
                c = cost + ((a + b) / 2 - t) ** 2 / (dur * .06) ** 2 - min(b - a, .8) * 2.2
                if (k, i) not in nxt or c < nxt[(k, i)][0]:
                    nxt[(k, i)] = (c, path + [i])
        best = nxt
    if not best:
        return None
    return [silences[i] for i in min(best.values())[1]]


def split_voice(mp3, lines, spoken, work):
    dur = length(mp3)
    for d in (.2, .14, .1):
        log = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(mp3), "-af", f"silencedetect=noise=-34dB:d={d}", "-f", "null", "-"], capture_output=True, text=True).stderr
        st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]
        en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
        sil = [(a, b) for a, b in zip(st, en) if a > .4 and b < dur - .2]
        cuts = cut_points(sil, [len(spoken[k]) + 4 for k in lines], dur) if len(sil) >= len(lines) - 1 else None
        if cuts:
            break
    if not cuts:
        sys.exit("The voice take has too few pauses to match the script. Give one file per line instead.")
    out, a = {}, 0.0
    for i, k in enumerate(lines):
        b = cuts[i][0] + .06 if i < len(cuts) else dur
        f = work / f"line-{k}.wav"
        run("ffmpeg", "-y", "-v", "error", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", mp3, "-ac", 1, "-ar", 48000, f)
        out[k] = f
        print(f"  voice {k:7} {a:6.2f} – {b:6.2f} s  {spoken[k]}")
        a = max(0, cuts[i][1] - .04) if i < len(cuts) else dur
    return out


SETUP = """async j => {
  ezNew();
  for (const [i, src] of j.photos.entries()) {
    let p = await makePhoto({src, label: (j.photo_names || [])[i] || '', png: src.startsWith('data:image/png')});
    if (!p.transparent && isMessy(p.img)) { try { const b = await cutoutPhoto(p.img, () => {}); p = await makePhoto({src: URL.createObjectURL(b), label: p.label, png: true}); } catch (e) { console.warn('background kept', e); } }
    state.photos.push(p);
  }
  if (j.variant !== undefined) EZ.turn = j.variant;
  Object.assign(EZ.f, {name: j.name, eng: j.engine || '', make: j.make || '', part: j.part || '', fit: j.fit || '', line: j.line || ''});
  if (j.series) { EZ.kind = j.series; EZ.kindSet = true; }
  if (!EZ.kind) EZ.kind = seriesFor({product: j.name + ' ' + (j.make || ''), writeup: j.engine || '', text: {headline: '', category: '', compat: ''}, specs: []});
  if (!EZ.f.make) EZ.f.make = {pumpup: 'Dowty', drumroll: 'NASCO'}[EZ.kind] || '';
  if (j.highlights) for (const k of Object.keys(EZ_FEATS)) EZ.feats[k] = j.highlights.includes(k);
  if (j.logo) { state.brandImg = await makePhoto({src: j.logo, png: true}); state.brandLogo = 'custom'; }
  if (!EZ.f.line) { EZ.kind = EZ.kind || seriesFor({product: j.name + ' ' + (j.make || ''), writeup: j.engine || '', text: {headline: '', category: '', compat: ''}, specs: []}); EZ.f.line = ezLines(EZ.kind)[(j.variant ?? 0) % ezLines(EZ.kind).length]; }
  const keep = [state.brandLogo, state.brandImg]; await ezResult(); if (j.logo) [state.brandLogo, state.brandImg] = keep;
  if (j.template) await ezUse({template: j.template, look: j.look || TEMPLATES[j.template].look, theme: j.theme || TEMPLATES[j.template].theme});
  clearTimeout(EZ.saveT);
  const o = {lang: j.lang || 'Hindi', mood: j.mood || 'drive', look: j.background ?? 0, seed: j.variant ?? 0, subs: true};
  const script = {...reelScript(state, o.lang, o.seed), ...(j.script || {})}; if (!rFacts(state).feats.length) delete script.feats;
  window.JOB = {o: {...o, script}};
  return {script, spoken: Object.fromEntries(Object.entries(script).map(([k, v]) => [k, rSay(v)])), caption: [state.caption, state.hashtags].join('\\n\\n'), design: [state.template, state.look, state.theme], slug: slug(state.text.headline)};
}"""
B64 = "async f => { const u = new Uint8Array(await (await f()).arrayBuffer()); let o = ''; for (let i = 0; i < u.length; i += 30000) o += String.fromCharCode(...u.subarray(i, i + 30000)); return btoa(o); }"


def main():
    from playwright.sync_api import sync_playwright
    job_file, preview = Path(sys.argv[1]).resolve(), "--preview" in sys.argv
    job, base = json.loads(job_file.read_text(encoding="utf8")), job_file.parent
    out = base / job.get("out", "out")
    work = out / "work"
    work.mkdir(parents=True, exist_ok=True)
    j = {**job, "photos": [data_url(base / p) for p in job["photos"]]}
    if job.get("logo"):
        j["logo"] = data_url(base / job["logo"])
    fonts()
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--autoplay-policy=no-user-gesture-required"])
        ctx = b.new_context(viewport={"width": 1280, "height": 900})
        ctx.route("**/config.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body="window.PARCO_CONFIG={users:[]};"))
        ctx.route("https://cdn.jsdelivr.net/npm/**", cdn)
        pg = ctx.new_page()
        pg.set_default_timeout(3600_000)
        pg.on("pageerror", lambda e: print("page error:", e))
        pg.goto(serve())
        pg.wait_for_selector("#ezDrop")
        pg.wait_for_timeout(1500)
        info = pg.evaluate(SETUP, j)
        print("design", *info["design"])
        for fmt, name in (("portrait", "instagram"), ("story", "whatsapp-status")):
            f = out / f"{info['slug']}-{name}.png"
            f.write_bytes(base64.b64decode(pg.evaluate(f"async () => ({B64})(() => renderBlob(state, '{fmt}'))")))
            print("saved", f)
        (out / f"{info['slug']}-caption.txt").write_text(info["caption"], encoding="utf8")
        keys, voice = [k for k in LINES if k in info["script"]], job.get("voice", "none")
        if voice == "none":
            pg.evaluate("() => { JOB.o.lang = 'none'; }")
        else:
            files = {k: base / voice[k] for k in keys} if isinstance(voice, dict) else split_voice(base / voice, keys, info["spoken"], work)
            pg.evaluate("""async v => { const ac = rAC(), B = {}; for (const [k, s] of Object.entries(v)) B[JOB.o.script[k]] = await ac.decodeAudioData(await (await fetch(s)).arrayBuffer()); speak = async t => polish(B[t]); }""", {k: data_url(f) for k, f in files.items()})
        for where, src in (job.get("scenes") or {}).items():
            src, ai = base / src, bool(job.get("ai_scenes"))
            if src.suffix.lower() in (".mp4", ".mov", ".webm", ".mkv", ".m4v"):
                d = work / f"frames-{where}"
                shutil.rmtree(d, ignore_errors=True)
                d.mkdir()
                run("ffmpeg", "-y", "-v", "error", "-i", src, "-t", 9, "-vf", "fps=30,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920", "-q:v", 4, d / "%04d.jpg")
                pg.evaluate("([k, ai]) => { (JOB.o.scenes ||= {})[k] = {frames: [], ai}; }", [where, ai])
                for f in sorted(d.glob("*.jpg")):
                    pg.evaluate("async ([k, s]) => { JOB.o.scenes[k].frames.push(await createImageBitmap(await (await fetch(s)).blob())); }", [where, data_url(f)])
            else:
                pg.evaluate("async ([k, s, ai]) => { (JOB.o.scenes ||= {})[k] = {img: await loadImg(s), ai}; }", [where, data_url(src), ai])
        dur = pg.evaluate("async () => { window.B = await reelBuild(state, {...JOB.o, scale: .25}); B.R.free(); return B.T.dur; }")
        print(f"reel {dur:.1f} s")
        if preview:
            shots = pg.evaluate("""async () => { const R = await new Reel(state, {...JOB.o, scale: .5}).load(); R.setTime(B.T); const o = []; for (const k of B.T.order) { const s = B.T.sc[k]; R.frame(s.t0 + (s.t1 - s.t0) * .72); o.push([k, R.gl.cv.toDataURL('image/jpeg', .9)]); } R.free(); return o; }""")
            for k, s in shots:
                (work / f"still-{k}.jpg").write_bytes(base64.b64decode(s.split(",")[1]))
            print("stills in", work)
            return b.close()
        t0 = time.time()
        pg.evaluate("""() => { window.P = 0; window.DONE = null; (async () => { const r = await reelRender(state, B, JOB.o, B.mix, p => { window.P = p; }); window.U = new Uint8Array(await r.blob.arrayBuffer()); window.DONE = 'ok'; })().catch(e => { window.DONE = String(e && e.message || e); }); }""")
        while not (done := pg.evaluate("() => window.DONE")):
            time.sleep(5)
            print(f"\r  video {pg.evaluate('() => window.P') * 100:3.0f}%", end="", flush=True)
        if done != "ok":
            sys.exit(f"\nThe video failed: {done}")
        raw, pcm, mp4 = work / "raw.mp4", work / "mix.pcm", out / f"{info['slug']}-reel.mp4"
        grab = "([n, i]) => { const u = window[n].subarray(i, i + 3000000); let o = ''; for (let k = 0; k < u.length; k += 30000) o += String.fromCharCode(...u.subarray(k, k + 30000)); return btoa(o); }"
        pg.evaluate("() => { const b = B.mix, n = b.length, d = new Int16Array(n * 2); for (let k = 0; k < 2; k++) { const s = b.getChannelData(k); for (let i = 0; i < n; i++) d[i * 2 + k] = Math.max(-1, Math.min(1, s[i])) * 32767; } window.A = new Uint8Array(d.buffer); }")
        for f, n in ((raw, "U"), (pcm, "A")):
            with open(f, "wb") as h:
                for i in range(0, pg.evaluate(f"() => {n}.length"), 3000000):
                    h.write(base64.b64decode(pg.evaluate(grab, [n, i])))
        b.close()
    run("ffmpeg", "-y", "-v", "error", "-i", raw, "-f", "s16le", "-ar", 48000, "-ac", 2, "-i", pcm, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", 20, "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", mp4)
    print(f"\nsaved {mp4} ({mp4.stat().st_size / 1e6:.1f} MB, {time.time() - t0:.0f} s)")


if __name__ == "__main__":
    main()
