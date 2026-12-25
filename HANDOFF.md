# Handoff

Read this first in a new session, then `CLAUDE.md` for how the code works. Update both before finishing.

**Last updated:** 25 December 2026

## What this is
PARCO Post Studio: a static web app (GitHub Pages, no server, no build step) that makes PARCO Engineering Corporation's social posts, and now reels, from product photos and a short write-up. Live at https://sneh2909.github.io/parco-post-studio/ from `main`.

This is paid client work: approval brings more projects. The people using it are not technical, so **Easy mode is the product**; the full studio is for whoever sets things up. Sneh wants as little manual work as possible and no mistakes in product facts.

## Where things stand
- **Branch:** everything is on `main` (pushed 25 December 2026 with the owner's approval): Easy mode, Series designs, the reel engine, the three brand identities, messages per part, people scenes and `tools/make_reel.py`. The laptop folder has the same files, but its git is still on `feature/brand-poster` at b3cb407 with them uncommitted, so sync it with `main` before pulling there.
- **Brands:** NASCO, Dowty and PARCO posts and reels each have their own logo header, colours and background.
- **Messages:** every part opens with its own question; questions and closing lines rotate.
- **From chat:** `tools/make_reel.py` turns a photo and a product name into post, caption and reel. People scenes come from a real site photo or clip, or an AI photo.
- **Posts:** 29 layouts. The 12 newest ("Series") copy the styles of the posts made with Instinct between 25 November and 23 December 2026.
- **Easy mode:** the opening screen. Photos → details → post, reel and caption, in English, Hindi or Gujarati, saved by itself.
- **Reels:** working from start to finish: script, Hindi voice, music, 3D-lit product scenes, MP4.

## Done on 25 December 2026
1. Went through all 21 posts on the Instagram page. Posts up to 23 November were mostly made with this app; the later ones came from Instinct. Those later styles became `series.js`.
2. Weekly series (Overhaul Monday, Pump Up Wednesday, Drum Roll Friday, Bharosa Saturday) and **✨ Auto style**, which picks the series from the product and never repeats the last style.
3. Fixed what was wrong in the Instinct posts: text running into other text, cut-off email lines, uneven contact strips.
4. Easy mode (`easy.js`), a much shorter reel window, app icon and install support, remembered brand logos.
5. Reel quality: cleaner cut-out edges, calmer lighting, Hindi lines that sound like speech.
6. Three brand identities (`brands.js`), messages per part (`messages.js`), people scenes, the chat maker script.
7. Fixed: products lost pale grey parts in the cut-out; wide products were cut off when turning; white-background photos were "cleaned" and lost steel; "Kit & Features" dropped machines from the suitable-for line.
8. The reel engine (`reels.js`), voice (`voice-worker.js`, `tools/voice_server.py`), week planner "Make all reels", tests.

## Decisions, and why
| Decision | Why |
|---|---|
| Reels are made in the browser, not in Blender or a Python tool | Nothing to install, works for the whole team, uses the laptop's GPU through WebGL and its video encoder. Blender needs true 3D models; guessing them from photos would show a wrong part. |
| The photo itself is lit and turned in 3D | It looks like a real 3D shot, and the product stays exactly as photographed. |
| When a cut-out looks unsafe, the photo is shown on a white card | Bright steel on white can lose pieces. Never damage the product. |
| Music is generated in code | No copyright claims. "Without music" export is there for adding a trending song in Instagram. |
| Voice: ElevenLabs, Monika Sogam (Premium Hindi Commercial), `eleven_v4` | Owner heard the built-in voice ("feels artificial"), then Tara and Monika, and chose Monika. The free built-in voice is only the fallback until a key is added. |
| NASCO is never called "genuine Ajax"; copy says "suitable for Ajax" | It is a replacement part from PARCO's own brand. |
| No "AI-made scene" text on the reel; Instagram's own AI label is used instead | Owner's choice. Meta requires that label for realistic AI pictures, video and voices, so nothing is built to hide AI content or remove its marks. For posts without the label: a real photo or clip, and no voice or a person's own recording. |
| AI makes people and places, never the product | An AI-drawn part could show the wrong shape. The product is always the real photo. |
| Easy mode is the default screen | The client's staff are not technical. |
| Script uses only facts on the post, never prices | Enquiry-only marketing; no invented claims. |
| The last scene is the 4:5 post, placed above Instagram's caption area | The reel cover then looks right in the profile grid. |

## The client's Instagram calendar
Monday: engine parts. Wednesday: Dowty hydraulic pumps. Friday: NASCO parts for self-loading concrete mixers. The app suggests the series from the brand and the product.

## Not verified yet
- **On the real laptop:** speed and sound in Chrome on Windows. Everything was tested in Chromium on Linux without a GPU. AAC sound (which Instagram expects) needs Chrome or Edge on Windows; the app warns if it is missing.
- **ElevenLabs licence:** the owner's account was on the free plan on 25 December 2026. That plan has no commercial licence, and voices from it must not go on PARCO's posts. Audio, photos and video made during a paid plan (Starter and up) may be used commercially. The built-in Kokoro voice (Apache 2.0) has no such limit.
- **Voice services from inside the app:** the Monika samples were made through the ElevenLabs connector, not with an API key in the app. Sarvam, ElevenLabs and Maya calls are written from their documentation. ElevenLabs may ask for a paid plan to use library voices through the API. If the browser blocks Sarvam, the app retries through `tools/voice_server.py`.
- First use downloads about 110 MB for the built-in voice.

## Next
1. Owner tries it on the laptop, adds an ElevenLabs key once (Make a reel → More choices → Voice settings), after moving that account to a paid plan. Use a key limited to text to speech with a credit limit: anyone using that browser profile can read it.
2. Better source photos: the built-in NASCO and Dowty photos are crops from the brochure and catalogue.
3. Owner uploads the CVPK, Mahle and other brand logos when a post needs them (each is remembered after the first upload).
4. Greeting posts and reels (festivals, Bharosa Saturday), which have no product.
5. See `TODO.md` for the rest.

## Testing
`pip install pytest playwright && python -m playwright install chromium`, then `python -m pytest tests -q`. Pictures of every layout and size go to `tests/out/`.
