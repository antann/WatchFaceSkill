# Zepp OS reference for watch faces

Collected from the official Zepp OS documentation and samples. "Verified" means it passes
`zeus build` (zeus-cli 1.10.x) and `scripts/smoke_test.mjs`. Behaviour on the simulator or on a
real watch must still be checked by the user (see "Not yet confirmed on a watch" below).

## Contents
- [Project structure (configVersion v3)](#project-structure-configversion-v3)
- [app.json](#appjson)
- [Watch face code (API_LEVEL 2.0+)](#watch-face-code-api_level-20)
- [Widgets used and their properties](#widgets-used-and-their-properties)
- [Design rules](#design-rules)
- [Always-On Display (AOD)](#always-on-display-aod)
- [Zeus CLI, installing, publishing](#zeus-cli-installing-publishing)
- [Not yet confirmed on a watch](#not-yet-confirmed-on-a-watch)
- [Sources](#sources)

Screen sizes and preview sizes per model: `devices.md`.

## Project structure (configVersion v3)

```
<Project>/
  app.json
  app.js                         App({ globalData: {}, onCreate() {}, onDestroy() {} })
  watchface/index.js             WatchFace({ build() { ... } })
  watchface/layout.js            generated
  assets/<target>.<st>/images/   images; in the code paths start at 'images/...'
  dist/                          produced by zeus build (.zab), not committed
```

- The assets folder is `<target name>.<st>`: target `active2` with `st: "r"` → `assets/active2.r/`.
- `st`: `r` round, `s` square, `b` band.
- API 1.0 samples use `assets/<target>/` and a `shared/` folder with polyfills: **not needed** in v3.

## app.json

Annotated example (real JSON allows no comments):

```jsonc
{
  "configVersion": "v3",                       // v1 is deprecated
  "app": {
    "appId": 1234567,                          // from the Zepp Console; must match when publishing
    "appName": "My Watch Face",
    "appType": "watchface",
    "version": { "code": 1, "name": "1.0.0" }, // for an update: code + 1
    "vender": "personal",                      // sic: spelled like this
    "description": "...",
    "icon": "images/preview.png"               // = round 314 x 314 preview
  },
  "permissions": [],
  "runtime": { "apiVersion": { "compatible": "2.0", "target": "2.0", "minVersion": "2.0" } },
  "targets": {
    "active2": {
      "module": { "watchface": { "path": "watchface/index", "main": 1, "editable": 0, "lockscreen": 1 } },
      "platforms": [{ "st": "r" }],
      "designWidth": 466                       // coordinates and images designed for 466 px
    }
  },
  "i18n": { "en-US": { "appName": "..." }, "zh-CN": {...}, "zh-TW": {...} },
  "defaultLanguage": "en-US",
  "debug": false
}
```

- `appId`: create the watch face in the Zepp Console first; the number is in the page URL
  (`...watchface?id=NNNNNNN`). **Never invent it.** `zeus build` refuses `appId: 0`
  ("appId is invalid"); `scripts/build.sh` uses a temporary id in a copy for test builds only.
- `designWidth`: zeus scales images and values passed to `px()` to other screens of the same
  shape. The build produces one `.zab` containing several `.zpk` (round 416, 454, 466, 480;
  different CPUs). The size that matters for a 466 watch is that of its own `.zpk`.
- `editable: 1` is for user-customisable watch faces: not used here.
- Module `path` without `.js`.

## Watch face code (API_LEVEL 2.0+)

The module API `@zos/...` starts at API_LEVEL 2.0 ("Start from API_LEVEL 2.0" on the
`createWidget` page). `runtime.apiVersion.minVersion` in `app.json` is the lowest API_LEVEL that
can install the face: keep it at `"2.0"` unless you use newer APIs.

```js
import ui from '@zos/ui'          // widgets, show_level, align
import { px } from '@zos/utils'   // scales design values to the real screen
WatchFace({ build() { ui.createWidget(ui.widget.IMG, { ... }) } })
```

- The global style `hmUI.createWidget(hmUI.widget.IMG, ...)` is the old API 1.0 one, used by many
  pages under `docs.zepp.com/docs/watchface/api/hmUI/...`: **do not mix the two styles**. Widget
  properties are the same.
- `show_level`: `ui.show_level.ONLY_NORMAL` (active screen), `ONLY_AOD` (Always-On) and
  `ONAL_AOD` (combine with `|`: `ONLY_NORMAL | ONAL_AOD` = visible in both).
- System widgets (below) update by themselves: **no JS timer** for time and date.

## Widgets used and their properties

Coordinates in design px, always passed through `px()`.

**IMG**: `x, y, w, h, src, show_level`. The background passes `w/h` = screen. `aod_indices.png`
is created without `w/h` (the build accepts it); when in doubt pass `w/h` = PNG size.

**IMG_TIME**: time with image digits.
`hour_zero: 1` (leading zero), `hour_startX/Y`, `hour_array` (10 paths, digits 0-9),
`hour_space`, `hour_align: ui.align.LEFT`, `hour_unit_sc/tc/en` (image after the hour, here the
colon), `minute_zero`, `minute_startX/Y`, `minute_array`, `minute_space`, `minute_align`,
`minute_follow: 1` (minutes follow the hour), `show_level`.
All digits need the same height and baseline; equal widths (tabular) stop the time "dancing".

**IMG_TIME, seconds**: the docs only say "minute second replaces hour": the keys are the hour
ones with the `second_` prefix (`second_zero, second_startX/Y, second_array, second_space,
second_align, second_follow`). The generator uses `second_follow: 0` with its own position,
because the seconds digits are smaller. No official sample shows digital seconds: check on the
simulator. Never seconds in AOD.

**IMG_WEEK**: `x, y, week_en, week_sc, week_tc`, 7 paths each; index 0 = Monday
(files `1.png`…`7.png`). `week_en` is used for **every** non-Chinese language: put the user's own
language there if they want it (e.g. LUN…DOM for Italian).

**IMG_DATE**: `day_startX/Y`, `day_zero`, `day_space`, `day_follow`, `day_align`,
`day_en_array/day_sc_array/day_tc_array` (10 digits). `month_*` and `year_*` also exist. Design
rule: the year is shown only together with month and day.

**TIME_POINTER**: hands. For `hour`, `minute`, `second`:
`<h>_centerX/Y` (rotation centre on screen), `<h>_posX/Y` (pivot **inside the image**),
`<h>_path`, then `<h>_cover_path/x/y` (cap drawn over that hand).
The hand image points up and has an **odd width**, so the pivot falls on a whole column. The cap
goes on the last hand drawn: `second_cover_*` on the active screen, `minute_cover_*` in AOD.

**TEXT_IMG** (system number): `x, y, w, h, type, font_array` (10 digits), `h_space`,
`align_h` (`LEFT`, `RIGHT`, `CENTER_H`), `unit_sc/en/tc`, `negative_image`, `dot_image`,
`show_level`, `invalid_image` (shown when the value is missing). `type`: `ui.data_type.STEP`
(0–99999), `HEART` (bpm), `BATTERY`, `CAL`, `DISTANCE`... (list: `data_type` page). No permission
in `app.json` is needed for these values (official samples use `permissions: []`).

**IMG_LEVEL** (image chosen by a level): `x, y, w, h, image_array, image_length, level`, plus
`type` and `show_level`. Used for the **weather icon**: `type: ui.data_type.WEATHER_CURRENT`,
`image_length: 29`. The watch face specification ("Type data" table, weather row) lists the codes:
0 cloudy, 1 showers, 2 snow showers, 3 sunny, 4 overcast, 5 light rain, 6 light snow, 7 moderate
rain, 8 moderate snow, 9 heavy snow, 10 heavy rain, 11 sandstorm, 12 sleet, 13 fog, 14 haze,
15 thunderstorm, 16 snowstorm, 17 floating dust, 18 extreme rainstorm, 19 rain and hail,
20 thunderstorm with hail, 21 heavy rainstorm, 22 dust, 23 heavy sandstorm, 24 rainstorm,
25 unknown, 26 cloudy night, 27 showers at night, 28 clear night ("The picture must correspond to
the number"). That `IMG_LEVEL` + `WEATHER_CURRENT` picks the weather icon is the usual Zepp watch
face convention but is not written on the widget page: check on the simulator.

**Temperature**: TEXT_IMG with `type: ui.data_type.WEATHER_CURRENT` (up to 3 digits; also
`WEATHER_LOW`/`WEATHER_HIGH`). The minus sign is `negative_image`; the unit `unit_sc/en/tc` and
`imperial_unit_sc/en/tc` (°F); the generator uses the same ° image for all. Spec: at most 5
characters `-000°`; missing value `--`.

**IMG_ANIM** (frame animation): `x, y, anim_path, anim_prefix, anim_ext, anim_fps,
anim_size, repeat_count` (0 = endless), `anim_repeat`, `anim_status`, `display_on_restart`,
`anim_complete_call`, `step`, `default_frame_index`. Files
`<anim_path>/<anim_prefix>_0..N-1.<anim_ext>`, numbered from 0, `anim_path` relative to the
assets folder (e.g. `images/snow`). Import `anim_status` by name:
`import ui, { anim_status } from '@zos/ui'` → `anim_status.START` (START, PAUSE, RESUME, STOP).
No documented limit on frames, fps or memory: keep animations `ONLY_NORMAL` and small. Drawing
order = creation order: animations after the background and before the texts. `zeus build`
re-encodes the PNGs; several animations make the `.zab` several MB (one `.zpk` per screen/CPU).

**Widgets not used yet** (battery, `IMG_STATUS`, `IMG_CLICK`...): before using one, read
`https://docs.zepp.com/docs/watchface/api/hmUI/widget/<NAME>/` and an official sample.
**Do not guess property names**: a wrong property gives no build error, it simply does nothing on
the watch. Outside China air quality is not available: use humidity.

## Design rules

From the Zepp watch face specification (v3+):
- **Languages**: English, Traditional and Simplified Chinese are required (others fall back to English).
- **Font** ≥ 22 px; watch face lines ≥ 1 px.
- **Margin** ≥ 2 px from the screen edge.
- **Top and bottom edges** are reserved for status indicators and the offline notice: keep
  important information away from them. Check on the simulator how much space they take.
- **Preview** (`preview.png`, the icon) showing **10:09**.
- **Images**: PNG 24-bit (RGB) or 32-bit (RGBA).

## Always-On Display (AOD)

From the "Screen-off mode" design page:
- black background; lit pixels ≤ 10 % of the screen (the generator prints the value; typical
  faces built with it stay around 2–5 %);
- no seconds;
- strokes ≥ 2 px (below 10 % lit area an outline is not mandatory);
- colours: at least one RGB channel ≥ 128; greys with RGB > 153; if a channel exceeds 182 on
  large elements, outlines ≤ 6 px.

## Zeus CLI, installing, publishing

| Command | What it does | Who runs it |
| --- | --- | --- |
| `npm install -g @zeppos/zeus-cli` | installs zeus (`zeus -v` to check) | the user |
| `zeus dev` | builds and connects the simulator, reloads on change | the user |
| `zeus login` | signs in with the Zepp developer account | the user |
| `zeus preview` | asks for the model and shows a QR code | the user |
| `zeus build` | creates `dist/<appId>-<Name>-<version>-<date>.zab` | anyone; `scripts/build.sh` in restricted environments |

**Install on the watch** (not through the computer's Bluetooth): first enable Developer Mode in
the Zepp app on the phone: Profile → Settings → About, tap the logo 7 times. Then
Profile → your watch → Developer Mode → scan icon → scan the QR of `zeus preview` → confirm.
It needs the same account as `zeus login`.

**Publish**: upload the `.zab` to the Zepp Console (Application Services → Watchface). The package
appId must match the registered watch face. A name cannot repeat another watch face of the same
developer. Supported devices are detected from the package; review takes 1–5 working days.
You also need a description (EN/SC/TC, max 400 characters) and review notes: see "Store texts"
in `SKILL.md`. Check the image rights and the font licences before publishing (bundled fonts
are OFL; system fonts such as Windows ones usually may not be redistributed).

## Not yet confirmed on a watch

Built and smoke-tested, but behaviour on a real device is for the user to check: digital seconds
in IMG_TIME, IMG_LEVEL weather icons, several IMG_ANIM at once (smoothness, battery), alpha of
overlay animation frames, IMG without `w/h` in AOD.

## Sources

- Device list: https://docs.zepp.com/docs/reference/related-resources/device-list/
- Watch face app.json: https://docs.zepp.com/docs/watchface/app-json/ (general: https://docs.zepp.com/docs/reference/app-json/)
- Screen adaptation, designWidth: https://docs.zepp.com/docs/guides/framework/device/screen-adaption/
- Watch face specification (also weather codes): https://docs.zepp.com/docs/watchface/specification/
- Watch face design: https://docs.zepp.com/docs/designs/customization/watchface/
- AOD: https://docs.zepp.com/docs/designs/customization/screen-off-mode/
- Widgets (hmUI style, same properties): https://docs.zepp.com/docs/watchface/api/hmUI/widget/IMG_TIME/ (and IMG, IMG_DATE, IMG_WEEK, TEXT_IMG, IMG_LEVEL, IMG_ANIM, TIME_POINTER, data_type)
- Widgets (new API): https://docs.zepp.com/docs/reference/device-app-api/newAPI/ui/widget/IMG_TIME/
- Samples: https://github.com/zepp-health/zeppos-samples (watchface/1.0/basketball, watchface/1.0/color-world, watchface/3.0/timer)
- CLI: https://docs.zepp.com/docs/guides/tools/cli/ · Simulator: https://docs.zepp.com/docs/guides/tools/simulator/
- Publishing: https://docs.zepp.com/docs/distribute/watchface/
