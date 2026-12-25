# PARCO Post Studio

Make branded social media posts for **PARCO Engineering Corporation**, Ahmedabad (since 1971): add product photos and a short write-up, pick a template, adjust anything, and download PNGs for Instagram/Facebook feed (1:1, 4:5) and WhatsApp Status (9:16). One more click turns the post into a reel.

**Live site:** https://sneh2909.github.io/parco-post-studio/

## How to use it (Easy mode)
1. Add 1 to 4 photos of one product. An untidy background is cleaned for you.
2. Type the product name. Add the engine, make and part number if you have them.
3. Pick a design, download the picture, make a reel, copy the caption.

Every post is saved on that computer by itself. The language switch at the top offers English, Hindi and Gujarati. **Full studio** opens every setting. In Chrome you can also install it like an app (install icon in the address bar).

For a natural reel voice, add an ElevenLabs or Sarvam key once: Make a reel → More choices → Voice settings.

## Features
- 29 templates for 1–4 photos, with 16 looks and 16 colour themes
- Weekly series (Overhaul Monday, Pump Up Wednesday, Drum Roll Friday, Bharosa Saturday) and **✨ Auto style**, which picks a fresh design each time
- **Three brands**: NASCO, Dowty and PARCO posts and reels carry their own logo, colours and background
- Messages change with the part and never repeat back to back
- **🎬 Make reel**: a 1080 × 1920 MP4 with 3D-lit product shots, Hindi, English or Gujarati voice, subtitles and royalty-free music, made on your own computer
- Every item can be moved, resized, restyled (20 fonts) or hidden; Undo/Redo; changes stay with that post
- Add text boxes, 44 decorations (with strength / amount / fade / rotate), and a WhatsApp enquiry button
- Background remover that runs in the browser (AI cut-out model, plus a plain-colour mode)
- PARCO logo watermark, brand logo box, product details, highlights
- Saved posts library: every saved post stays in the browser on that device; Back up / Restore moves posts between devices
- Sign-in with separate user IDs; each user's saved posts are kept separately

## Run it locally
It is a static site, so any local web server works:

```bash
python -m http.server 8000
# then open http://localhost:8000
```
(Opening `index.html` directly from disk will not load the background-remover model; use a server.)

## User accounts
Each person signs in with their own user ID and password, and their saved posts are kept separately (in that browser).
```bash
node tools/users.mjs list
node tools/users.mjs add ramesh "a-strong-password" "Ramesh"
node tools/users.mjs password ramesh "new-password"
node tools/users.mjs remove ramesh
git commit -am "Update users" && git push
```
Accounts live in `config.js` as salted PBKDF2 hashes. The sign-in screen keeps casual visitors out, but the site and its code are public, so use strong passwords.

## Project layout
| Path | What it is |
|---|---|
| `index.html` | The whole app: HTML, CSS and JavaScript (canvas rendering, templates, editor) |
| `assets.js` | Built-in images as data URLs: PARCO and NASCO logos, sample product photos |
| `brands.js`, `messages.js` | Brand identities; what to say about each part |
| `tools/make_reel.py` | Post, caption and reel from one JSON file, without opening the app |
| `series.js` | The Series templates and weekly series |
| `easy.js` | Easy mode, the 3-step opening screen |
| `reels.js`, `voice-worker.js` | The reel engine and its built-in voice |
| `tools/voice_server.py` | Optional: Maya voice on an NVIDIA GPU |
| `vendor/` | MP4 writer (mp4-muxer, MIT) |
| `HANDOFF.md` | Current state and next steps |
| `config.js` | Sign-in accounts (user IDs + password hashes) |
| `models/` | Background-remover models (silueta, u2netp), base64 text so GitHub Pages serves them |
| `ortw/` | ONNX Runtime WebAssembly binary used by the background remover |
| `tools/users.mjs` | Add, remove or change sign-in accounts in `config.js` |

## Deploy
GitHub Pages serves the `main` branch from the repository root. Every push to `main` updates the site in a minute or two.
