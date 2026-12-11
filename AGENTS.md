# Instructions for AI agents

This repository contains one Agent Skill: **`skills/zepp-watchface/`**.

When the user wants to create or modify a Zepp OS watch face for an Amazfit watch (from a photo
or an illustration, previews, Always-On Display, animations, app.json/appId, zeus build, installing
on the watch, Zepp Console store texts):

1. Read `skills/zepp-watchface/SKILL.md` first and follow its workflow.
2. Use the bundled tools instead of writing your own: `skills/zepp-watchface/generator/` and
   `skills/zepp-watchface/scripts/`.
3. Keep the user's watch faces in their own workspace folder, never inside `skills/`.
4. Look at the generated previews before saying anything works. If you cannot view images, say so
   and ask the user to check them.

Working on the skill itself (not on a watch face): see `CONTRIBUTING.md`; run `pytest` before
committing.
