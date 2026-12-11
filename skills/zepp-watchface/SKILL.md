---
name: zepp-watchface
description: Create or modify Zepp OS watch faces for round Amazfit watches (Active 2, Balance, Cheetah, T-Rex, GTR 4...) from a photo or illustration. Use for a new watch face from an image; changing variants, positions, colours, fonts, hands, date, weather, heart rate, steps or the Always-On Display (AOD); frame animations (snow, flame, twinkling lights, glowing windows, sleeping Z); previews; app.json and appId; zeus build errors; installing on the watch with a QR code; Zepp Console store texts.
---

# Zepp OS watch faces

## Principle

Graphics are never drawn by hand and `layout.js` is never edited by hand. The chain is:

config (`.py`) → `generator/watchface_generator.py` → PNG + `layout.js` → generic `index.js` → zeus

Every change follows the same loop:
1. edit the config;
2. regenerate;
3. **look** at the previews;
4. smoke test;
5. build.

Paths below are relative to this skill folder (`<skill>`). Run Python without `-I` if Pillow is
installed in the user site. Requirements: Python ≥ 3.9 with `pillow` and `numpy`; Node ≥ 18 for
the smoke test, Node ≥ 22 for zeus-cli (build, install).

## Map

| Path | Role | Who edits it |
| --- | --- | --- |
| `<workspace>/watchfaces/<slug>.py` | config: image, circle, STYLES, VARIANTS | **you, this is where you work** |
| `generator/watchface_generator.py` | engine: background, digits, hands, previews, layout | only for new elements |
| `<Project>/app.json` | v3 manifest: appId, target, designWidth, i18n names | you, by hand |
| `<Project>/watchface/index.js` | creates system widgets from `LAYOUT` (copy of `templates/watchface/index.js`) | only for new elements |
| `<Project>/watchface/layout.js`, `assets/<target>.r/images/` | generated | **never by hand** |
| `<workspace>/previews/<Project>/` | check PNGs | generated |

References: `references/generator.md` (every config key, animations, pitfalls),
`references/zepp-os.md` (widgets, app.json, design and AOD rules, zeus, sources),
`references/devices.md` (screen and preview sizes of round models), `references/example_config.py`
(a complete config: panels, analog hands, all five animations).

## Viewing images

You must look at the previews before saying anything works. If you can open images, open the
PNGs yourself. If you cannot, say so and ask the user to open them and describe problems;
never claim a preview "looks fine" without seeing it. GIFs cannot be judged from one frame: use
`scripts/frame_sheet.py` (see "Animate").

## Create a new watch face

1. **Ask the user** for what you cannot infer:
   - name (and English, 简体, 繁體 names if they want them);
   - the image;
   - watch model (default Amazfit Active 2 Round; sizes in `references/devices.md`; round only);
   - **appId**: the user creates the watch face in the Zepp Console and the number is in the URL
     `...watchface?id=NNNNNNN`. Never invent it. Without it the scaffold writes `0`, which is
     fine for the PNG previews and for test builds with `scripts/build.sh`, but `zeus preview`
     (install on the watch), `zeus build` and publishing need the real id.
2. **Look at the image.** Good: a round illustration on a plain background, or a square photo.
   **Reject** mockups with time, date or icons already printed (they clash with the widgets) and
   collages: ask for a clean image or a crop.
3. Create the skeleton (it also measures the usable circle):
   ```
   python <skill>/scripts/new_watchface.py --name "Reindeer" --folder Reindeer --image reindeer.jpg \
       --workspace . [--app-id 1234567] [--name-en ... --name-sc ... --name-tc ...]
   ```
   For another watch add `--screen --preview --target --device` (values from `devices.md`).
4. Check the circle: `python <skill>/scripts/measure_circle.py reindeer.jpg --check circle.png`
   and look at it: the red circle must sit just inside the drawing.
5. The starting positions are generic. Pick plain areas (sky, snow, wall) away from the subject
   and update VARIANTS. Prefer **dark panels behind the texts** (most readable on photos); light
   text with `DARK_VEIL`/dark panels on dark areas, dark text with `LIGHT_VEIL` on light areas.
   Then run the "Modify" loop, steps 2–6.
6. Write a short `README.md` in the project: what it shows, variants, animations, how to build.

## Modify a watch face

1. Edit `watchfaces/<slug>.py`. Keys of STYLES and VARIANTS: `references/generator.md`.
2. Try without touching the project:
   `python <skill>/generator/watchface_generator.py --config watchfaces/<slug>.py --previews-only`
3. Look at `variants.png`, `aod.png`, `real_size.png` and the single `<variant>_normal.png` /
   `_aod.png` (and `preview_360x360.png`, the store one). Check:
   - text is readable on the picture;
   - digits are not spaced apart;
   - nothing important near the top and bottom edges (status bar area);
   - the printed AOD lit-pixel % is ≤ 10.

   If something is wrong, go back to step 1.
4. Apply: `python <skill>/generator/watchface_generator.py --config watchfaces/<slug>.py --variant <v>`
5. `node <skill>/scripts/smoke_test.mjs <Project>`: last line must start with `OK`.
6. Test build: `bash <skill>/scripts/build.sh <Project> <work dir>` (Windows without bash:
   `powershell -ExecutionPolicy Bypass -File <skill>/scripts/build.ps1 -Project <Project> -WorkDir <work dir>`);
   last line `== OK: <zab>`.
7. For a new release, increase `version.code` and `version.name` in `app.json`.

## Animate a watch face

Animations are `IMG_ANIM` frame sequences, on the active screen only (never in AOD). Variant keys
(details and parameters in `references/generator.md`):

| Wanted effect | Key | How it works |
| --- | --- | --- |
| snow falling over everything | `snowfall` | transparent W × W frames, no snow on panels |
| candle / lantern / fire | `flame` | opaque crops around the flame; the light around it pulses |
| blinking lights (tree, garlands, city) | `twinkle_lights` | finds warm dots in `zone` by itself; groups light up in turn; optional `star` |
| flickering windows / lamps | `window_glow` | discs `lights=[((x, y), r)]`, fireplace-like flicker, own rhythm each |
| sleeping Z | `zzz` | Z letters rising from `start` to `end`, growing and fading |

Steps:
1. Find coordinates: enlarge `background_WxW.png` with a grid (or crop it) and note centres and
   radii. Areas under panels are excluded automatically.
2. Put the keys in an `ANIMATIONS` dict and add it to a variant: `dict(PANELS, **ANIMATIONS)`
   (model: `references/example_config.py`).
3. `--previews-only`, then check the motion with the frame sheet:
   ```
   python <skill>/scripts/frame_sheet.py --config watchfaces/<slug>.py --variant <v> \
       --box x0,y0,x1,y1 --zoom 3 --times 0,0.5,1,1.5 --out frames.png
   ```
   The effect must be visible (on the wrist details are tiny: 466 px ≈ 33 mm) and must not cover
   texts, eyes or faces.
4. `twinkle_lights` prints how many lights it found: missing areas → lower `threshold` or
   `contrast`; ornaments taken as lights → add circles to `skip`.
5. "Modify" loop from step 4. Tell the user that smoothness and battery use must be tried on the
   watch.

Lessons: a wide halo on lights looks milky → sharp core + warm halo (`core`, `glow`);
recolouring a flame makes it flat → only the light around it changes; keep Z letters and
sparkles away from eyes and texts.

## Build and install

**Restricted environments** (sandboxes, CI, no admin rights): `npm install -g` or the global npm
cache may fail with `EPERM`. `scripts/build.sh` / `build.ps1` install zeus-cli inside a work
folder and build a copy of the project. Login, QR preview and simulator are interactive: the
user runs them.

**On the watch** the user does it, not through the computer's Bluetooth. First `appId` in
`app.json` must be the real Console id (zeus refuses `0`). Give these steps for a normal terminal:
```
npm install -g @zeppos/zeus-cli   # once; on EPERM: npm cache clean --force
zeus login
cd <Project>
zeus preview                      # choose the watch model, a QR code appears
```
Then in the Zepp app: Profile → the watch → Developer Mode → scan icon → QR → confirm.
Developer Mode is enabled by tapping the logo 7 times in Profile → Settings → About.
Simulator: `zeus dev`. Store package: `zeus build` → `dist/*.zab` (one `.zpk` per screen size and
CPU inside; the one that matters is the `.zpk` of the target screen).

## Store texts (Zepp Console)

When the user publishes, they may ask for:
- **Description** in English, Simplified and Traditional Chinese (the Console languages), plus
  their own language if they want, **max 400 characters** each: count the characters
  (`len(s)` in Python) before handing them over. Content: subject of the image, animations,
  data shown (time, date, heart rate, steps, weather, temperature), battery-friendly AOD. In 简体
  AOD is «息屏显示», in 繁體 «恆亮顯示». For a version without animations say which sentence to drop.
- **Review notes** (English, for the reviewers): screen model; data from system widgets only (no
  timers, network or permissions); animations on the active screen only and never over texts;
  AOD with the % of lit pixels; which language `week_en` shows. Leave a placeholder for the image
  rights and never write "tested on device" unless the user did.
- **Images**: `preview.png` (icon, e.g. 314 × 314) and `previews/<Project>/preview_360x360.png`.

## Checklist before saying "done"

- [ ] Previews looked at (by you or, if you cannot view images, by the user); `preview.png` shows **10:09**.
- [ ] Weekdays in EN, SC and TC (`week_en/sc/tc`); no boxes in the Chinese glyphs.
- [ ] Font ≥ 22 px, ≥ 2 px from the edge, nothing important near the top and bottom edges.
- [ ] AOD: black background, lit pixels ≤ 10 %, no seconds, strokes ≥ 2 px.
- [ ] Smoke test `OK` and build `== OK`.
- [ ] appId is the real Console id (or the user knows it is still 0).
- [ ] Tell the user what is **not** verified: simulator and real watch are theirs to try.

## Common errors

| Symptom | Cause | Fix |
| --- | --- | --- |
| `appId is invalid, please confirm it` | `appId: 0` in app.json | set the Console id; `build.sh` uses a temporary id for test builds |
| `Cannot find module 'zeppos-app-utils'` | zeus-cli on Node < 22 | install Node 22 or newer |
| `EPERM ... npm-cache` | sandbox / restricted npm | `scripts/build.sh` or `build.ps1`; the user runs zeus in a normal terminal |
| `Unexpected token '﻿' ... is not valid JSON` | app.json saved with a UTF-8 BOM | save it as UTF-8 without BOM |
| `No module named PIL` | `python -I` or another Python | `pip install pillow numpy` for that Python; run without `-I` |
| `error: font '...' not found` | font not bundled or installed | use a bundled font, an installed one, or an absolute path |
| `error: ... unknown keys` / `uses style ...` | typo in the config | fix the key/style name listed in the message |
| `animation '...' is empty` | positions all under panels | move `zone`, `lights` or `start`/`end` |
| Digits 3, 4, 5, 7, 9 below the baseline | font with old-style digits | font with lining digits (the bundled default) |
| Digits or date spaced apart | stroke or glow widen the cells | reduce `glow_*`; no stroke on the date, use a veil/panel |
| Black or white crescent on the edge | wrong circle | `measure_circle.py --check` |
| Unreadable text | low contrast with the picture | panel/veil + opposite colour, or move the text |
| Boxes instead of Chinese | Latin font used for CJK | `CJK_FONTS` (bundled default) |
| Preview changes with no edit | previews show today's date | normal |
| New widget property has no effect | guessed name | read the official widget page |
| New animation missing on the watch | old `index.js` without the `LAYOUT.animations` loop | copy `templates/watchface/index.js` |
