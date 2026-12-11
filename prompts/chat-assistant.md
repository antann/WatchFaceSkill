# Using the skill in a chat assistant

For chat assistants that can run Python in a sandbox but do not install skills (or when you do
not want to install it). The assistant generates graphics and previews; **you** build and install
on your computer, because zeus needs Node and your Zepp login.

## What you need

- `zepp-watchface.zip` (from the repository Releases, or `python tools/package_skill.py`).
- Your image (a round illustration on a plain background, or a square photo, without printed
  time or icons).

## Steps

1. Start a new chat and upload `zepp-watchface.zip` and your image.
2. Paste the prompt below, filling in the parts in angle brackets.
3. Look at the previews it shows you and ask for changes until you like them.
4. Download the project zip it gives you and unzip it. If the appId was "none yet", create the
   watch face in the Zepp Console and put its id in `<Project>/app.json` as `appId` (zeus refuses
   `0`). Then, in a terminal:
   ```
   npm install -g @zeppos/zeus-cli
   zeus login
   cd <Project>
   zeus preview        # scan the QR with the Zepp app (Developer Mode)
   ```

## Prompt

```text
I uploaded zepp-watchface.zip (an Agent Skill) and an image. Unzip the skill and read
zepp-watchface/SKILL.md, then follow its "Create a new watch face" workflow with its own scripts
(do not write your own generator):

- watch face name: <name>
- watch: <Amazfit Active 2 Round, or another round model>
- appId from the Zepp Console: <number, or "none yet">
- what I want on it: <digital time / analog hands, date, heart rate, steps, weather, animations...>

Install pillow and numpy if they are missing. Work in a folder outside the skill. Show me
previews/<Project>/variants.png and aod.png after each change and tell me the AOD lit-pixel %.
Node and zeus are not available here: skip the smoke test and the build and tell me to run them.
When I say it is final, apply the variant I chose and give me the <Project> folder as a zip.
```
