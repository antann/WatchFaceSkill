# Zepp Watch Face Skill — design

Date: 2026-12-10 · Status: draft for approval

## 1. Intent

Turn the private `zepp-watchface` skill (built inside the author's private watch face project,
Italian, Windows-only, Claude Code-specific) into a **public, open-source, English** repository
that lets **any AI assistant** (Claude, ChatGPT/Codex, Gemini, Cursor, …) help anyone create
Zepp OS watch faces for Amazfit watches from a photo or illustration.

Why: the skill and its generator already produce good, store-ready watch faces; the author wants
everybody to be able to use them, regardless of language, OS or AI vendor.

Success looks like: a stranger clones the repo, drops the skill folder into their agent (or uploads
the zip to a chat assistant), gives it an image, and gets a Zeus project that builds with
`zeus build`, with previews they can check — on Windows, macOS or Linux.

## 2. Goals, non-goals, anti-goals

Goals
- One self-contained skill folder following the open **Agent Skills** format (`SKILL.md` with
  `name` + `description` frontmatter, plus bundled scripts and references).
- Usable by: Claude Code, Claude.ai (zip upload), OpenAI Codex CLI, Gemini CLI, Cursor and other
  agents that read `AGENTS.md`; chat-only assistants (ChatGPT web, Gemini web) through a pasteable
  prompt + uploaded zip, with the build done by the user locally.
- Everything in English: docs, code identifiers, comments, CLI flags, config keys, messages.
- Cross-platform: Windows, macOS, Linux; no hardcoded `C:\Windows\Fonts`.
- Keep **all** current generator features (see §5.3).
- A working example that ships with the repo and is verified in CI.
- Open source: MIT for code; bundled fonts under their own OFL licence.

Non-goals
- A PyPI package or a `pip install` CLI (option B, rejected).
- Automating `zeus login`, QR preview, simulator or store submission.
- Other platforms (Wear OS, Garmin, Apple Watch).
- A GUI.
- Migrating the private source project to the new skill (may happen later, separately).

Anti-goals (a failure even if it works)
- Needing Windows, Claude Code or any single vendor to run.
- Shipping copyrighted images or non-redistributable fonts (Microsoft fonts, third-party pictures).
- Leaking the author's private data: real/provisional appIds, local paths, e-mail, personal
  project names presented as the user's own.
- Vendor-specific hacks that break the common `SKILL.md` format.

## 3. Constraints

- Python ≥ 3.9 with Pillow and numpy (the generator's only dependencies today). No raqm required.
- Node ≥ 18 for `smoke_test.mjs` and `@zeppos/zeus-cli`.
- Zepp OS rules already in the skill stay: font ≥ 22 px, AOD lit pixels ≤ 10 %, no seconds in AOD,
  `preview.png` 314 × 314 showing 10:09, configVersion v3 `app.json`.
- Default device: Amazfit Active 2 (Round), 466 × 466. Other **round** Amazfit screens of any size
  via the config (`W`, `TARGET`, `PREVIEW_SIZE`, `DIAMETER_MM`, `DEVICE`) and `new_watchface.py`
  flags — the generator already reads these from the config, so no redesign. `references/devices.md`
  lists round models with size and target (from the official device list). **Square/rectangular
  screens are a non-goal** for v1 (noted in README). *(builder's call, approved via review)*
- appIds must never be invented: the skill must tell the user to create the face in the Zepp
  Console and copy the id from `...watchface?id=NNNNN`. Until then a clearly-marked placeholder.

## 4. Approaches (decided)

| | Approach | Trade-off | Outcome |
| --- | --- | --- | --- |
| A | Self-contained skill folder (generator, scripts, templates, references, fonts inside) + `AGENTS.md` + chat prompt + example | simplest install, one standard; generator less visible to non-AI users | **chosen** |
| B | Python package on PyPI + thin skill | versioning and reuse without AI; much more work, two things to keep in sync | rejected |
| C | Docs-only skill, AI rewrites the generator each time | throws away tested code, inconsistent results | rejected |

## 5. Design

### 5.1 Repository layout

```
WatchFaceSkill/
├── README.md                 what it is, gallery, install per AI, quick start
├── LICENSE                   MIT
├── AGENTS.md                 pointer for agents that read AGENTS.md (Codex, Cursor, …)
├── CONTRIBUTING.md
├── CHANGELOG.md
├── prompts/
│   └── chat-assistant.md     paste into ChatGPT/Gemini web together with the skill zip
├── skills/
│   └── zepp-watchface/       ← THE skill: copy this folder into any agent
│       ├── SKILL.md
│       ├── generator/
│       │   └── watchface_generator.py
│       ├── scripts/
│       │   ├── new_watchface.py       scaffold project + config
│       │   ├── measure_circle.py      (was misura_cerchio.py)
│       │   ├── frame_sheet.py         (was fotogrammi.py)
│       │   ├── smoke_test.mjs
│       │   └── build.sh / build.ps1   local zeus-cli build in a work dir (was build_sandbox.sh)
│       ├── templates/
│       │   ├── app.json, app.js, watchface/index.js
│       │   └── config.py
│       ├── references/
│       │   ├── generator.md           config contract, keys, pitfalls
│       │   ├── zepp-os.md             widgets, app.json, AOD, design rules, sources
│       │   └── devices.md             screen sizes / targets for common Amazfit models
│       └── fonts/                     OFL fonts + OFL.txt
├── examples/
│   └── night-mountains/               demo: generated image, config, Zeus project, previews
│       ├── make_image.py              draws the source illustration procedurally (no rights issues)
│       ├── night_mountains.py         config
│       └── NightMountains/            Zeus project (generated assets committed)
├── tools/
│   └── package_skill.py               builds dist/zepp-watchface.zip for chat uploads
├── docs/design/                       this document
└── .github/workflows/ci.yml
```

### 5.2 Workspace model (replaces the hardcoded private layout)

- The user works in **any folder** (their "workspace"). The skill folder is never written to.
- A watch face = a **config file** + a **Zeus project folder**. The generator is called with
  `--config path/to/<slug>.py`; every path inside the config (`IMAGE`, `PROJECT`, `PREVIEWS`) is
  resolved **relative to the config file**.
- `new_watchface.py --workspace <dir>` (default: current dir) creates `<dir>/<Folder>/` and
  `<dir>/watchfaces/<slug>.py`. It refuses to overwrite.
- Previews go to `<workspace>/previews/<Project>/` by default.
- Scripts locate the skill via `__file__`, never via assumptions about `.claude/`.

### 5.3 Generator (`watchface_generator.py`)

Faithful port of the private generator (1466 lines) with English names. All features kept:
background crop/resize/sharpen, digital time with tabular digits, seconds, date + weekday
(EN/SC/TC), heart rate, steps, weather icons (29), temperature, veils (ellipse, band, panel),
analog hands + AOD hands, AOD time/date, AOD decoration, animations (snowfall, flame, twinkle
lights, window glow, zzz), previews (per variant, comparisons, real size, 360 × 360, animated GIF
with shared palette), `layout.js` writer, AOD lit-pixel %.

Renames (config contract):

| old | new |
| --- | --- |
| `FOTO`, `FOTO_CENTRO`, `FOTO_RAGGIO` | `IMAGE`, `IMAGE_CENTER`, `IMAGE_RADIUS` |
| Italian project/previews/device names | `PROJECT`, `PREVIEWS`, `DEVICE` |
| Italian style/variant names | `STYLES`, `VARIANTS`, `DEFAULT_VARIANT` |
| `LATO_PREVIEW`, `SETTIMANA`, `DIAMETRO_MM` | `PREVIEW_SIZE`, `WEEKDAYS`, `DIAMETER_MM` |
| `FONT_LATINO`, `FONT_LATINO_VAR`, `DIMENSIONI_LANCETTE` | `FONT`, `FONT_VARIATION`, `HAND_SIZES` |
| `VELO_SCURO`, `VELO_CHIARO` | `DARK_VEIL`, `LIGHT_VEIL` |
| colours `CREMA, ORO_CHIARO, ORO, BRUNO, BLU_NOTTE, ROSSO, BIANCO, NERO` | `CREAM, LIGHT_GOLD, GOLD, BROWN, NIGHT_BLUE, RED, WHITE, BLACK` |
| variant keys `ora, secondi, battito, passi, meteo, temperatura, data, veli, lancette, ora_aod, data_aod, stella_aod` | `time, seconds, heart, steps, weather, temperature, date, veils, hands, aod_time, aod_date, aod_decoration` |
| animations `neve_anim, candela, lucine, finestre, zzz` | `snowfall, flame, twinkle_lights, window_glow, zzz` |
| style keys `spazio, icona, solo_contorno` | `spacing, icon, outline_only` |
| Italian CLI flags | `--config, --variant, --previews-only` |
| image folders in assets (`meteo`, `neve`, `candela`, …) | English names (`weather`, `snow`, `flame`, …) |

`layout.js` keys and `templates/watchface/index.js` are renamed consistently.

Generic tweaks:
- `aod_decoration` = any small image/shape instead of the Christmas star (star stays as one option).
- Step icon: neutral footprint by default; the paw stays as an option (`steps_icon="paw"`).
- Weekdays default `MON..SUN`, Chinese defaults unchanged; a commented example for other languages.

### 5.4 Fonts (cross-platform)

- Resolution order for a font name: absolute path → `skills/zepp-watchface/fonts/` → OS font dirs
  (Windows `%WINDIR%\Fonts`, macOS `/Library/Fonts`, `/System/Library/Fonts`, `~/Library/Fonts`,
  Linux `/usr/share/fonts`, `/usr/local/share/fonts`, `~/.fonts`, `~/.local/share/fonts`, searched
  recursively). Clear error naming what was searched.
- Bundled defaults (OFL, small): a condensed sans with lining digits for time/data (DIN-like,
  replacing Palatino/Bahnschrift), a regular sans for preview captions, a script/rounded face for
  `zzz`, and **subset** CJK fonts (Noto Sans SC/TC Bold, only the weekday glyphs 周週一二三四五六日)
  so Chinese weekdays work everywhere at a few KB. `fonts/OFL.txt` + `fonts/README.md` list sources.
- The generator renders Chinese only for weekdays (`week_sc`, `week_tc`); store texts are plain text,
  not rendered, so the CJK subsets are enough. Caption and `zzz` fonts are Latin-only.
- Exact font picks are the builder's call, subject to: lining digits (no old-style), legible at
  22 px, OFL. The Pillow/raqm pitfalls section stays in `references/generator.md`.

### 5.5 SKILL.md

- Frontmatter: `name: zepp-watchface`; an English `description` stating when to use it (create
  or modify a Zepp OS watch face for Amazfit; previews; AOD; app.json/appId; zeus build errors;
  installing on the watch).
- Body ≤ ~250 lines, vendor-neutral wording: "open/view the PNG" instead of "Read";
  "a temporary work directory" instead of "scratchpad"; sandbox notes become a generic
  "restricted environments" section (npm EPERM/permissions → local install via `build.sh`).
- Same workflow as today: principle (config → generator → PNG + layout.js → index.js → zeus),
  modify loop, new face, animate, build/install on watch (QR via Zepp app Developer Mode),
  Zepp Console store texts (≤ 400 chars, EN/SC/TC — the languages the Console asks for — plus the
  user's own language if they want it; review notes in English), checklist, common errors.
- Agents that cannot view images are told to say so and ask the user to check the previews.
- All author-specific content removed (appIds, private watch face names, user requests); generic
  lessons kept (e.g. "sharp core + warm halo for lights", "never recolour the flame itself").

### 5.6 Multi-AI entry points

- `AGENTS.md` (root): short; tells the agent the skill lives in `skills/zepp-watchface/` and to
  read its `SKILL.md` first.
- `README.md` "Install" section, one block per assistant, with the **verified** skill locations at
  build time (Claude Code `~/.claude/skills/` or `<project>/.claude/skills/`; Claude.ai upload zip;
  Codex, Gemini CLI, Cursor: their current documented skill/rules locations). Paths are checked
  against official docs (web) when writing; anything unverifiable is written as "see your tool's docs".
- `prompts/chat-assistant.md`: for chat assistants with a Python sandbox (ChatGPT Code
  Interpreter, etc.): upload `zepp-watchface.zip` + image, paste the prompt; the assistant runs the
  generator, shows previews, returns the Zeus project as a zip; the user runs `zeus build/preview`
  locally.
- `tools/package_skill.py` → `dist/zepp-watchface.zip` (skill folder only); attached to GitHub
  releases by CI.

### 5.7 Example and CI

- `examples/night-mountains/make_image.py` draws a round illustration with Pillow — deterministic,
  no rights issues: night sky, stars, moon, mountains, snow, a small cabin with lit windows, a
  lantern and a string of warm lights. Weather/heart/step icons are already procedural in the
  generator (no image assets). Variants: `panels` (default, dark panels behind texts), `analog`,
  and `animated` = panels + **all five animations** (snowfall, flame on the lantern, twinkle
  lights, window glow, zzz from the cabin chimney) so every feature is exercised in CI.
- Generated Zeus project and previews committed so the README can show a gallery.
- CI (GitHub Actions, ubuntu + windows + macos): install Pillow/numpy, run `make_image.py`,
  run generator `--previews-only` and full, run `smoke_test.mjs` → `OK`, `node --check` on JS,
  `package_skill.py`. A separate job runs `zeus build` on ubuntu: it needs no login (verified locally with the
  sandbox build), non-blocking so a Zeus/npm outage does not fail the repo.

### 5.8 Licence and repo

- `LICENSE`: MIT, copyright line with the author's name and email (user's decision).
  Same name and e-mail as author/contact in README and CONTRIBUTING.
- Fonts: OFL-1.1, own folder licence.
- Local git repo initialised with an initial commit. **Creating the public GitHub repo and pushing
  is done only after the user's explicit go-ahead.**

## 6. Verification before "done"

- Demo regenerates on this machine; previews looked at; AOD ≤ 10 %.
- `smoke_test.mjs` → `OK`; `build.sh` (local zeus-cli) → `== OK` on the demo.
- Generator run with fonts resolved **only** from the bundled folder (system fonts hidden) still
  works → proves cross-platform font path.
- Regression check (one-off, manual, on the author's Windows machine, not in CI): a private
  animated watch face config is translated by hand to the new keys, the new generator is pointed at the same
  Microsoft fonts by absolute path, and its previews are compared with the old ones (pixel diff,
  then side-by-side review of any difference). Nothing from that project is committed.
- grep for Italian words / author data / `C:\` in the repo → none left (except this design doc's
  history references).

## 7. Left to the builder

- Exact OFL font choices within §5.4 constraints.
- Internal function names, code structure inside the generator, splitting it into modules if useful.
- Wording of README/SKILL.md, gallery layout, CI details.
- The procedural drawing of the demo image.
