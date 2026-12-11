# Zepp Watch Face Skill Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Public, English, MIT-licensed repo with a vendor-neutral `zepp-watchface` Agent Skill (generator, scripts, templates, references, fonts), a demo, multi-AI entry points and CI.

**Architecture:** Port of the private Italian skill + its private generator into one self-contained folder `skills/zepp-watchface/`. Config file → generator → PNG + `layout.js` → generic `index.js` → zeus. Paths resolve relative to the config file; fonts resolve bundled → OS dirs.

**Tech Stack:** Python ≥ 3.9 (Pillow, numpy; dev: pytest, fonttools), Node ≥ 18 (smoke test, `@zeppos/zeus-cli`), GitHub Actions.

**Spec:** `docs/design/2026-12-10-zepp-watchface-skill-design.md`

**Source (read-only):** the private skill folder (= `$OLD`) and the private generator (= `$GEN`), outside this repository.

## Global Constraints

- Everything English: code identifiers, comments, CLI flags, messages, docs.
- Python ≥ 3.9 + Pillow + numpy only at runtime; no raqm needed.
- No hardcoded `C:\Windows\Fonts`, no paths outside the skill folder or the user's config.
- Zepp rules: font ≥ 22 px; AOD lit pixels ≤ 10 %; no seconds in AOD; `preview.png` 314 × 314 at 10:09; configVersion v3.
- Renames exactly as in spec §5.3 table.
- Never invent appIds: placeholder `0` with comment `# set the appId from the Zepp Console (…watchface?id=NNNNN)`.
- No author data except name and email in LICENSE/README/CONTRIBUTING; no private project names, appIds or local paths anywhere in the repo (checked by `tests/test_docs.py`).
- Fonts bundled only if OFL-1.1.
- Commits: no Claude/AI references, no `Co-Authored-By` trailer (user rule).

## Review Focus

1. Running the generator from a cwd other than the config's folder → outputs still land next to the config (test in Task 2).
2. A font name that exists nowhere → error listing every searched directory, not a Pillow traceback (test in Task 1).
3. Source image that is RGBA, palette-mode or non-square → background still correct, RGB, W × W (test in Task 2).
4. Paths with spaces (`C:\Users\Jane Doe\…`) passed to `build.sh`, `new_watchface.py`, `smoke_test.mjs` (tests in Tasks 3–4).
5. Machine with no system fonts (Linux CI, cloud sandbox) → full demo builds from bundled fonts only (Task 9 + CI).

---

### Task 1: Repo skeleton, bundled fonts, font resolver

**Files:**
- Create: `LICENSE` (MIT, author's name and email), `.gitignore` (`__pycache__/`, `dist/`, `node_modules/`, `.pytest_cache/`, `*.zab`), `requirements.txt` (`pillow`, `numpy`), `requirements-dev.txt` (`-r requirements.txt`, `pytest`, `fonttools`)
- Create: `skills/zepp-watchface/fonts/` with OFL fonts + `OFL.txt` + `README.md` (font, source URL, licence)
- Create: `tools/subset_cjk.py` — builds `NotoSansSC-Bold-weekdays.ttf`, `NotoSansTC-Bold-weekdays.ttf` with glyphs `周週一二三四五六日`
- Create: `skills/zepp-watchface/generator/fonts.py`
- Test: `tests/test_fonts.py`

**Interfaces:**
- Produces: `fonts.font_dirs() -> list[Path]` (only the bundled dir when env `ZEPP_WATCHFACE_NO_SYSTEM_FONTS=1`); `fonts.find_font(name: str) -> Path` (raises `FontNotFoundError(name, searched: list[Path])`); `fonts.load_font(name: str, size: int, variation: str | None = None) -> ImageFont.FreeTypeFont`; constants `DEFAULT_FONT`, `CAPTION_FONT`, `CAPTION_FONT_BOLD`, `ZZZ_FONT`, `CJK_FONTS = {"sc": ..., "tc": ...}` naming bundled files.

Font picks (builder's call within spec §5.4): condensed bold sans with lining digits (e.g. Barlow Semi Condensed Bold), caption sans regular+bold (e.g. Noto Sans), rounded/script for zzz (e.g. a Google Fonts OFL face). Download from the google/fonts GitHub repo.

- [ ] **Step 1:** `git init` in `WatchFaceSkill`, create files above (fonts downloaded, CJK subset built with `tools/subset_cjk.py`).
- [ ] **Step 2: Write failing tests** in `tests/test_fonts.py`:
  - `test_find_bundled_font`: `find_font(DEFAULT_FONT).parent.name == "fonts"`.
  - `test_absolute_path_wins(tmp_path)`: copy a bundled font to `tmp_path/x.ttf`; `find_font(str(tmp_path/"x.ttf")) == tmp_path/"x.ttf"`.
  - `test_missing_font_lists_dirs`: `pytest.raises(FontNotFoundError)`; `str(e)` contains `"nope.ttf"` and the bundled fonts dir.
  - `test_cjk_subset_has_weekdays`: with fontTools, cmap of both CJK fonts contains every char of `周週一二三四五六日`.
  - `test_no_system_fonts_env(monkeypatch)`: with `ZEPP_WATCHFACE_NO_SYSTEM_FONTS=1`, `font_dirs()` has length 1 and `find_font(DEFAULT_FONT)` still works.
  - `test_lining_digits`: render `"0123456789"` with `load_font(DEFAULT_FONT, 100)`; bbox bottom of `"3"`, `"4"`, `"7"`, `"9"` equals that of `"0"` (± 1 px).
- [ ] **Step 3:** Run `pytest tests/test_fonts.py -v` → FAIL (module missing).
- [ ] **Step 4:** Implement `fonts.py`. Search order: absolute/existing path → bundled dir → `%WINDIR%\Fonts`, `%LOCALAPPDATA%\Microsoft\Windows\Fonts` → `/Library/Fonts`, `/System/Library/Fonts`, `~/Library/Fonts` → `/usr/share/fonts`, `/usr/local/share/fonts`, `~/.fonts`, `~/.local/share/fonts` (recursive, case-insensitive filename match, cached).
- [ ] **Step 5:** Run tests → PASS.
- [ ] **Step 6:** Commit `Add repo skeleton, bundled OFL fonts and font resolver`.

### Task 2: Generator port

**Files:**
- Create: `skills/zepp-watchface/generator/watchface_generator.py` (port of `$GEN`)
- Test: `tests/test_generator.py`, fixture `tests/fixtures/mini/` (`mini.py` config + `make_fixture_image()` in `tests/conftest.py`)

**Interfaces:**
- Consumes: `fonts.load_font`, `fonts.CJK_FONTS`, `fonts.DEFAULT_FONT`.
- Produces:
  - CLI: `python watchface_generator.py --config <file.py> [--variant <v>] [--previews-only]`
  - `load_config(path: Path) -> None` (exec into module globals; resolves `IMAGE`, `PROJECT`, `PREVIEWS` relative to the config's folder; raises `ConfigError` naming missing required keys `IMAGE, PROJECT, IMAGE_CENTER, IMAGE_RADIUS, STYLES, VARIANTS, DEFAULT_VARIANT`)
  - `build(variant: str) -> dict` (was `costruisci`), `render(data, aod, ...)` (was `simula`), `aod_lit_ratio(im) -> float` (was `pixel_accesi`)
  - Output layout keys (`layout.js`, camelCase): `time, seconds, date, hands, heart, steps, weather, temperature, flame, snow, animations, aodIndices, aodDecoration, aodTime, aodDate, aodHands`
  - Asset folders: `time, sec, date, week_en, week_sc, week_tc, hands, hands_aod, time_aod, date_aod, week_*_aod, weather, num_<style>, temp_<style>, snow, flame, twinkle_lights, window_glow, zzz`; files `ic_heart.png`, `ic_steps.png`, `aod_decoration.png`, `aod_indices.png`
  - Preview outputs (English): `background_WxW.png`, `<variant>_normal.png`, `<variant>_aod.png`, `variants.png`, `aod.png`, `real_size.png`, `preview_360x360.png`, `<variant>_animation.gif`, `weather_icons.png`; project `preview.png` stays.
  - New config keys: `steps_icon` (`"footprint"` default | `"paw"`), `aod_decoration=dict(shape="star"|"dot"|"none", center=(x,y))`.

Port rules: translate names per spec §5.3, keep algorithms and numeric constants identical, replace `FONTS / name` with `fonts.load_font`, default `WEEKDAYS["en"] = MON..SUN`. Optionally split into modules (`icons.py`, `animations.py`, `previews.py`) — builder's call.

- [ ] **Step 1: Write failing tests** (`tests/test_generator.py`, fixture image = synthetic 600 × 600 disk drawn in conftest, mini config with variants `digital` [time+seconds+date+heart+steps+weather+temperature+veils+aod_time+aod_date+aod_decoration] and `analog` [hands+date]):
  - `test_missing_keys_named`: config without `STYLES` → `ConfigError` message contains `"STYLES"`.
  - `test_paths_relative_to_config(tmp_path, monkeypatch)`: copy fixture to `tmp_path/"my dir"`, `chdir` elsewhere, run CLI `--previews-only` → `tmp_path/"my dir"/previews/Mini/digital_normal.png` exists.
  - `test_full_run_writes_project`: CLI `--variant digital` → `Mini/watchface/layout.js` contains `time:` and `heart:`; `Mini/assets/active2.r/images/week_sc/` has 7 PNG; `preview.png` is 314 × 314.
  - `test_aod_budget`: for both variants `aod_lit_ratio(...) <= 0.10`.
  - `test_odd_source_images` (parametrize RGBA, P, 800 × 500): background PNG is mode RGB, 466 × 466.
  - `test_round_other_size`: same config with `W = 480`, `PREVIEW_SIZE = 320` → background 480 × 480, `preview.png` 320 × 320.
- [ ] **Step 2:** Run `pytest tests/test_generator.py -v` → FAIL.
- [ ] **Step 3:** Port `$GEN` into `watchface_generator.py` per rules above.
- [ ] **Step 4:** Run tests → PASS; open `previews/Mini/variants.png` and `aod.png` and look: digits evenly spaced, no tofu in Chinese weekdays.
- [ ] **Step 5:** Commit `Port watch face generator to English and cross-platform paths`.

### Task 3: Templates and smoke test

**Files:**
- Create: `skills/zepp-watchface/templates/app.json`, `app.js`, `watchface/index.js`, `config.py` (ports of the private templates, English, new layout keys from Task 2)
- Create: `skills/zepp-watchface/scripts/smoke_test.mjs` (port of `$OLD/scripts/smoke_test.mjs`, English messages, final line `OK`)
- Test: `tests/test_smoke.py`

**Interfaces:**
- Consumes: Task 2 layout keys and asset folder names.
- Produces: `node smoke_test.mjs <project dir> [target]` → exit 0 and last line `OK`; nonzero + `FAIL: <reason>` otherwise. `index.js` creates widgets for every Task 2 layout key, loops over `LAYOUT.animations`.

- [ ] **Step 1: Write failing tests** (pytest calling node via subprocess; skip if `node` missing):
  - `test_smoke_ok`: fixture project generated with Task 2 in a dir named `"with space"` → returncode 0, stdout ends `OK`.
  - `test_smoke_detects_missing_image`: delete `images/time/5.png` → returncode ≠ 0, output contains `time/5.png`.
- [ ] **Step 2:** Run → FAIL.
- [ ] **Step 3:** Write templates + smoke test. `app.json` template: `appId` placeholder `0`, names en-US/zh-CN/zh-TW/it-IT placeholders, target from flags.
- [ ] **Step 4:** Run → PASS. `node --check` on `index.js`, `app.js`.
- [ ] **Step 5:** Commit `Add Zeus templates and smoke test`.

### Task 4: Helper scripts

**Files:**
- Create: `skills/zepp-watchface/scripts/measure_circle.py`, `new_watchface.py`, `frame_sheet.py`, `build.sh`, `build.ps1`
- Test: `tests/test_scripts.py`

**Interfaces:**
- Consumes: templates (Task 3), `watchface_generator` (Task 2).
- Produces:
  - `measure_circle.py <image> [--check <png>]` → prints `center=(x, y) radius=r`; `measure(path: Path) -> tuple[tuple[int,int], int]`.
  - `new_watchface.py --name <str> --folder <Folder> --image <path> [--app-id N] [--name-en/--name-sc/--name-tc] [--target active2 --screen 466 --preview 314 --device "Amazfit Active 2"] [--workspace <dir>]` → creates `<ws>/<Folder>/` and `<ws>/watchfaces/<slug>.py`; exits 1 with message if either exists.
  - `frame_sheet.py --config <file> --variant <v> --box x0,y0,x1,y1 [--zoom 3] [--times 0,0.5,1] --out <png>`.
  - `build.sh <project> <workdir>` / `build.ps1 -Project -WorkDir`: local zeus-cli install in `<workdir>/zeus`, copy project, `zeus build`, last line `== OK: <zab>`.
- [ ] **Step 1: Write failing tests:**
  - `test_measure_circle_synthetic`: disk centre (300, 310) r 250 on white 640 × 640 → centre within 3 px, radius within 3 px.
  - `test_new_watchface_scaffold(tmp_path)` with workspace `tmp_path/"a b"`: files exist, config has measured `IMAGE_CENTER`, `app.json` `appId == 0` when `--app-id` omitted; second run → returncode 1, nothing modified.
  - `test_new_then_generate`: scaffolded config runs through generator `--previews-only` with returncode 0.
  - `test_frame_sheet`: on Task 2 fixture with `snowfall` → output PNG exists, width = boxes × zoom × len(times) (± padding).
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement (ports of `$OLD/scripts/*`). **Step 4:** Run → PASS.
- [ ] **Step 5:** Run `bash build.sh <fixture project> <tmp>` once manually → `== OK`.
- [ ] **Step 6:** Commit `Add helper scripts: scaffold, circle measure, frame sheet, build`.

### Task 5: Demo example

**Files:**
- Create: `examples/night-mountains/make_image.py`, `night_mountains.py`, generated `source.png`, `NightMountains/` project, `previews/NightMountains/`
- Test: `tests/test_example.py`

**Interfaces:**
- Consumes: everything above.
- Produces: variants `panels` (default), `analog`, `animated` (panels + `snowfall`, `flame`, `twinkle_lights`, `window_glow`, `zzz`); applied variant `panels`.

- [ ] **Step 1:** Write `make_image.py` (deterministic, seed fixed): night sky gradient, stars, moon, mountains, snow, cabin with ≥ 2 lit windows, lantern, string of warm lights. Look at `source.png`.
- [ ] **Step 2: Write failing test** `test_example_builds`: run `make_image.py`, generator `--previews-only` → stdout reports twinkle lights found ≥ 5; every variant AOD ≤ 10 %; `animated_animation.gif` exists.
- [ ] **Step 3:** Write config; iterate with `--previews-only` + looking at `variants.png`, `aod.png`, `real_size.png`, `frame_sheet.py` per animation until readable and animations visible and not over texts.
- [ ] **Step 4:** Apply `--variant panels`; smoke test `OK`; `build.sh` `== OK`.
- [ ] **Step 5:** Run test → PASS. Commit `Add night-mountains example`.

### Task 6: One-off regression check (not committed)

- [ ] **Step 1:** In the scratchpad, copy a private animated watch face config (+ base configs it execs) and translate keys by hand; set `FONT`, `CJK_FONTS`, zzz font to absolute `C:\Windows\Fonts\...` paths as the old one used.
- [ ] **Step 2:** Run old generator (previews only) and new `--previews-only` to separate output dirs.
- [ ] **Step 3:** Pixel-diff each `<variant>_normal.png` / `_aod.png` pair (`ImageChops.difference`, report max and % pixels > 8). Expected: identical or only differences explained by date/renamed icons (steps icon default footprint → set `steps_icon="paw"` for the check). Investigate anything else; fix generator; rerun Tasks 2–5 tests.
- [ ] **Step 4:** Record result in one line in `CHANGELOG.md` ("verified equivalent to the original private generator on a real face"). Commit only if code changed.

### Task 7: Skill docs and multi-AI entry points

**Files:**
- Create: `skills/zepp-watchface/SKILL.md`, `references/generator.md`, `references/zepp-os.md`, `references/devices.md`, `AGENTS.md`, `prompts/chat-assistant.md`, `README.md`, `CONTRIBUTING.md`, `CHANGELOG.md`
- Test: `tests/test_docs.py`

- [ ] **Step 1: Write failing tests:**
  - `test_skill_frontmatter`: `SKILL.md` starts with `---`, YAML has `name == "zepp-watchface"`, `description` 50–1024 chars, no other required keys missing; body ≤ 300 lines.
  - `test_links_resolve`: every relative path in backticks or links in `SKILL.md`, `README.md`, `AGENTS.md`, `references/*.md` that starts with `scripts/`, `references/`, `templates/`, `generator/`, `examples/`, `prompts/` exists.
  - `test_no_private_data`: grep repo (excluding `.git/`) for the private names, appIds, paths and Italian identifiers listed in the test → no hits.
  - `test_email_only_where_allowed`: the author's email appears only in `LICENSE`, `README.md`, `CONTRIBUTING.md`.
- [ ] **Step 2:** Run → FAIL.
- [ ] **Step 3:** Fetch current official docs (web) for skill locations of Claude Code, Claude.ai, OpenAI Codex CLI, Gemini CLI, Cursor; anything unverified → "see your tool's documentation".
- [ ] **Step 4:** Write docs: translate `$OLD/SKILL.md` and its references per spec §5.5 (vendor-neutral, author data removed, generic lessons kept, "if you can't view images, ask the user to check previews"); `devices.md` from the official device list (round models: name, resolution, target/platform); README with gallery from Task 5 previews, install per AI, quick start, limits (square screens not supported, simulator/watch tested by user); `prompts/chat-assistant.md` per spec §5.6.
- [ ] **Step 5:** Run → PASS. Commit `Add skill documentation and multi-assistant entry points`.

### Task 8: Packaging and CI

**Files:**
- Create: `tools/package_skill.py`, `.github/workflows/ci.yml`, `.github/workflows/release.yml`
- Test: `tests/test_package.py`

**Interfaces:**
- Produces: `python tools/package_skill.py [--out dist]` → `dist/zepp-watchface.zip` whose top folder is `zepp-watchface/` containing `SKILL.md`; excludes `__pycache__`, `*.pyc`.

- [ ] **Step 1: Write failing test** `test_zip_layout`: names include `zepp-watchface/SKILL.md`, `zepp-watchface/generator/watchface_generator.py`, `zepp-watchface/fonts/OFL.txt`; none contains `__pycache__`.
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement. **Step 4:** Run → PASS.
- [ ] **Step 5:** `ci.yml`: matrix ubuntu/windows/macos × Python 3.9 & 3.12, Node 20; `pip install -r requirements-dev.txt`; `pytest -v`; `node --check` on templates. Job `zeus-build` (ubuntu, `continue-on-error: true`): `bash skills/zepp-watchface/scripts/build.sh examples/night-mountains/NightMountains $RUNNER_TEMP`. `release.yml`: on tag `v*`, run package and attach zip to the GitHub release.
- [ ] **Step 6:** Commit `Add skill packaging and CI`.

### Task 9: Final verification

- [ ] **Step 1:** `pytest -v` → all pass.
- [ ] **Step 2:** Bundled-fonts-only run with `ZEPP_WATCHFACE_NO_SYSTEM_FONTS=1` (Task 1) → demo regenerates without errors; look at previews.
- [ ] **Step 3:** Look at final demo previews; build `== OK`.
- [ ] **Step 4:** `python tools/package_skill.py`; unzip into scratchpad and run the scaffold + generator from the unzipped copy → works.
- [ ] **Step 5:** Commit any fixes; tag `v0.1.0` locally. Do **not** create the GitHub repo or push — ask the user.
