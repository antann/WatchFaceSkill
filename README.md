# Zepp Watch Face Skill

An open-source **Agent Skill** that lets an AI assistant (Claude, ChatGPT/Codex, Gemini, Cursor
and other agents) turn a photo or an illustration into a **Zepp OS watch face** for round Amazfit
watches: digital or analog time, date, heart rate, steps, weather, Always-On Display and frame
animations, with previews to check before installing.

![Example watch face, three variants](examples/night-mountains/previews/NightMountains/variants.png)

| Always-On Display | Animated variant |
| --- | --- |
| ![AOD](examples/night-mountains/previews/NightMountains/aod.png) | ![Animation](examples/night-mountains/previews/NightMountains/animated_animation.gif) |

*The example `examples/night-mountains`: the picture itself is drawn by code, so it is free to use.*

## What you get

- **A workflow the AI follows** (`skills/zepp-watchface/SKILL.md`): ask for name, image, watch
  model and appId; measure the picture; place texts on readable areas; look at the previews;
  check the Zepp rules; build; explain how to install on the watch; write the store texts.
- **A generator** (Python, Pillow + numpy) that draws every image the watch needs and the
  layout: tabular digits, seconds, weekdays in English and Chinese, heart rate, steps, 29 weather
  icons, temperature, panels and veils behind the texts, analog hands, Always-On Display under
  10 % lit pixels, and animations: **snowfall, flickering flame, twinkling lights, glowing
  windows, sleeping Z**.
- **Previews**: every variant, the AOD screen, real-size sheet, 360 × 360 store image, animated GIF.
- **Checks**: a smoke test of the Zeus project without the simulator, and a build script that
  works even where `npm install -g` is not allowed.
- Works on **Windows, macOS and Linux**: fonts are bundled (OFL), nothing depends on one OS or
  one AI vendor.

Supported watches: round Amazfit models with Zepp OS API_LEVEL 2.0+ (Active 2 Round by default,
Balance, Cheetah, T-Rex 3, GTR 4, Falcon, Active Edge...). See
[`devices.md`](skills/zepp-watchface/references/devices.md). Square and band screens are not
supported yet.

## Requirements

- Python 3.9+ with `pip install pillow numpy`
- Node.js 22+ for zeus-cli (build, install on a watch: `npm install -g @zeppos/zeus-cli`); the smoke
  test alone runs on Node 18+
- The Zepp app on your phone with Developer Mode, and a Zepp developer account to publish

## Install the skill

Get the repository (`git clone https://github.com/antann/WatchFaceSkill.git`) or download
`zepp-watchface.zip` from the Releases page. The skill is the folder `skills/zepp-watchface/`:
copy the **whole folder** (it contains scripts, templates and fonts).

| Assistant | Where the skill goes |
| --- | --- |
| **Claude Code** | `~/.claude/skills/zepp-watchface/` (all projects) or `<project>/.claude/skills/zepp-watchface/` |
| **Claude apps** (claude.ai, desktop) | upload `zepp-watchface.zip` in the Skills section of Settings (code execution must be enabled) |
| **OpenAI Codex CLI** | `~/.agents/skills/zepp-watchface/` or `<repo>/.agents/skills/zepp-watchface/` |
| **ChatGPT** | Skills → upload `zepp-watchface.zip` (where Skills are available for your plan) |
| **Gemini CLI** | `gemini skills install <path or git URL>`, or copy to `~/.gemini/skills/` / `<project>/.gemini/skills/` |
| **Cursor** | `<project>/.cursor/skills/zepp-watchface/` (Cursor also reads `.claude/skills/` and `.codex/skills/`) |
| **Other agents** | open this repository: [`AGENTS.md`](AGENTS.md) points them to the skill |
| **Chat without skills** | upload the zip and paste the prompt in [`prompts/chat-assistant.md`](prompts/chat-assistant.md) |

Skill locations change between tool versions: if a path does not work, check your tool's
documentation for "Agent Skills". Build the zip yourself with `python tools/package_skill.py`
(→ `dist/zepp-watchface.zip`).

## Quick start

Ask your assistant, in any language:

> Make a Zepp watch face for my Amazfit Active 2 from `cat.jpg`: digital time on a dark panel,
> date, heart rate and steps, with snow falling.

The assistant will create, in your folder:

```
watchfaces/cat.py          the config it edits
Cat/                       the Zeus project (app.json, watchface/, assets/)
previews/Cat/              PNG previews to look at
```

Then install it on the watch yourself. First create the watch face in the
[Zepp Console](https://console.zepp.com) and put its id in `Cat/app.json` as `appId` (zeus
refuses the placeholder `0`):

```
cd Cat
zeus login
zeus preview          # choose your watch, scan the QR in the Zepp app (Developer Mode)
```

### Without an AI

Everything also works by hand:

```
python skills/zepp-watchface/scripts/new_watchface.py --name "Cat" --folder Cat --image cat.jpg
python skills/zepp-watchface/generator/watchface_generator.py --config watchfaces/cat.py --previews-only
# edit watchfaces/cat.py, look at previews/Cat/*.png, repeat
python skills/zepp-watchface/generator/watchface_generator.py --config watchfaces/cat.py --variant digital
node skills/zepp-watchface/scripts/smoke_test.mjs Cat
```

Every config key is documented in
[`references/generator.md`](skills/zepp-watchface/references/generator.md).

## Publishing

Create the watch face in the [Zepp Console](https://console.zepp.com) first: its id (in the URL)
goes into `app.json` as `appId`. Then `zeus build` and upload the `.zab`. The skill can write the
store description (English, 简体, 繁體, ≤ 400 characters) and the review notes. Make sure you own
the rights to your image.

## Limits

- Previews and the smoke test are not the simulator: always try the watch face on the simulator
  (`zeus dev`) or on your watch, especially animations (smoothness, battery).
- Round screens only; Zepp OS API_LEVEL 2.0+ (`minVersion` in `app.json`). Builds are checked
  for the Active 2 (466 px); other models are untested: check their previews and try them.
- The AI must be able to run Python (and Node for the checks). Chat assistants without a
  terminal can generate the graphics, but you build and install locally.

## Repository layout

```
skills/zepp-watchface/      the skill (copy this folder)
  SKILL.md                  workflow for the AI
  generator/                watchface_generator.py, fonts.py
  scripts/                  new_watchface, measure_circle, frame_sheet, smoke_test, build
  templates/                app.json, app.js, watchface/index.js, config.py
  references/               generator.md, zepp-os.md, devices.md
  fonts/                    bundled OFL fonts
examples/night-mountains/   complete example (config, project, previews)
prompts/                    prompt for chat assistants
tools/                      packaging and font-subset scripts
tests/                      pytest suite
```

## Licence

Code: [MIT](LICENSE) © 2026 Antonio Annunziata <antann@gmail.com>.
Bundled fonts: SIL Open Font License 1.1 (see `skills/zepp-watchface/fonts/`).
Zepp, Zepp OS and Amazfit are trademarks of Zepp Health; this project is not affiliated with them.
