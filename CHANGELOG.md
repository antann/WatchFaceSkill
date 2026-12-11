# Changelog

## 0.1.0 — 2026-12-11

First public release.

- `zepp-watchface` Agent Skill: SKILL.md, references (generator, Zepp OS, devices), templates.
- Generator (Python, Pillow + numpy): background crop, digital time with seconds, date and
  weekdays (EN/SC/TC), heart rate, steps, weather icons (29), temperature, veils and panels,
  analog hands, Always-On Display, animations (snowfall, flame, twinkle lights, window glow,
  zzz), previews, animated GIF, `layout.js`. Verified pixel-identical to the original private
  generator on a real animated watch face (previews and GIFs).
- Cross-platform font lookup with bundled OFL fonts (Barlow, Pacifico, Chinese weekday subsets).
- Scripts: `new_watchface.py`, `measure_circle.py`, `frame_sheet.py`, `smoke_test.mjs`,
  `build.sh` / `build.ps1` (local zeus-cli, temporary appId for test builds).
- Example `examples/night-mountains` with all animations.
- Entry points for Claude, Codex, Gemini CLI, Cursor, ChatGPT and other agents.
