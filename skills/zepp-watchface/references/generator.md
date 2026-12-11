# The generator `generator/watchface_generator.py`

Python ≥ 3.9 with Pillow and numpy (`pip install pillow numpy`). No other dependency; Pillow's
optional raqm library is **not** needed.

```
python generator/watchface_generator.py --config <file.py> [--variant <v>] [--previews-only]
```

- `--config`: the watch face config. Every path in it is relative to the config file, so the
  command works from any folder.
- `--variant`: which variant to write into the Zeus project; default `DEFAULT_VARIANT`.
- `--previews-only`: generate previews only, leave the Zeus project untouched.
- Previews of **every** variant are always regenerated. For each variant it prints the % of lit
  AOD pixels and the layout keys; with `twinkle_lights` also how many lights it found.
- Exit code 2 with `error: ...` (no traceback) for config problems: missing keys, unknown variant
  keys, unknown style names, missing image, fonts not found.

Outputs:
- `<PREVIEWS>/` (default `previews/<Project>` next to the config):
  `background_WxW.png`, `<variant>_normal.png`, `<variant>_aod.png`, `variants.png` (active
  screens, grid of 3 columns), `aod.png`, `real_size.png` (all variants at physical size:
  `DIAMETER_MM` at 96 dpi, open at 100 % zoom), `preview_360x360.png` (applied variant, round,
  transparent corners: for the store), `weather_icons.png` (if weather is used),
  `<variant>_animation.gif` (if animated).
- The project: `assets/<TARGET>.r/images/` (emptied and rewritten), `images/preview.png`
  (`PREVIEW_SIZE`, round, 10:09) and `watchface/layout.js`.
- Deterministic for a given date: previews show 10:09 and **today's** date, so regenerating on
  another day changes those PNGs even with no edits.

Animated GIF: every animation at its own fps; length = least common multiple of the cycles
(frames / fps), sampled at the highest fps; shared palette and unchanged pixels transparent, so
72 frames stay around 0.5–1 MB.

## Config contract

The config is executed with `exec` **inside the generator module**. It can therefore use the
colours (`CREAM, LIGHT_GOLD, GOLD, BROWN, NIGHT_BLUE, RED, WHITE, BLACK`), the veils
(`DARK_VEIL`, `LIGHT_VEIL`) and `W`, and it can redefine engine functions, e.g. a different
`background()` for a rectangular photo cropped off-centre.

| Variable | Required | Meaning |
| --- | --- | --- |
| `IMAGE` | yes | source image, relative to the config |
| `PROJECT` | yes | Zeus project folder, relative to the config |
| `IMAGE_CENTER`, `IMAGE_RADIUS` | yes | circle to crop from the image (`scripts/measure_circle.py`) |
| `STYLES` | yes | text styles, see below |
| `VARIANTS` | yes | variants, see below |
| `DEFAULT_VARIANT` | yes | variant used without `--variant` |
| `TARGET` | no (`active2`) | target name in app.json → `assets/<TARGET>.r/` |
| `W` | no (466) | screen side = `designWidth` (`devices.md`) |
| `PREVIEW_SIZE` | no (314) | side of `preview.png` |
| `DEVICE` | no | device name, written in the `layout.js` comment |
| `PREVIEWS` | no (`previews/<PROJECT>`) | previews folder, relative to the config |
| `WEEKDAYS` | no (MON…SUN / 周一… / 週一…) | `week_en/sc/tc`, Monday first |
| `FONT`, `FONT_VARIATION` | no (`BarlowSemiCondensed-Bold.ttf`, None) | Latin font file name or path; named instance of a variable font |
| `CJK_FONTS` | no (bundled weekday subsets) | `{"sc": ..., "tc": ...}` |
| `STEPS_ICON` | no (`footprint`) | `footprint` or `paw` |
| `DIAMETER_MM` | no (33.5) | physical display diameter for `real_size.png` |
| `HAND_SIZES` | no (proportional to W) | `dict(hour=(length, tail, width), minute=(...))` |
| `SECOND_HAND` | no (proportional to W) | `(length, tail)` |

Fonts: a name is looked up in the bundled `fonts/` folder, then in the system font folders
(Windows, macOS, Linux), recursively; an absolute path also works. Set
`ZEPP_WATCHFACE_NO_SYSTEM_FONTS=1` to check that a face builds with bundled fonts only.

### Style (`STYLES["name"] = dict(...)`)

| Key | Use |
| --- | --- |
| `size` | size in px (≥ 22, Zepp rule) |
| `fill` | RGBA text colour |
| `stroke`, `stroke_fill` | outline in px and its colour (0/None = none) |
| `glow`, `glow_alpha`, `glow_r`, `glow_spread` | halo under the text: RGB colour, opacity 0-255, blur, spread |
| `spacing` | px between weekday and day (date), minutes and seconds (seconds), icon and number (data) |
| `icon` | side in px of the heart/steps icon (default 0.8 × digit height) |
| `outline_only` | `True`: draw the outline only (AOD time) |
| `font`, `font_variation` | Latin font and instance for this style only |

Stroke and glow widen the digit cells. For the date use `stroke=0` and no glow, and get the
contrast from a veil or panel in the background.

### Variant (`VARIANTS["name"] = dict(...)`)

Centres are `(x, y)` in px on the `W × W` design. Unknown keys are an error (typos are caught).

| Key | Produces | Widget |
| --- | --- | --- |
| `title` | caption in the previews | — |
| `time=(style, center)` | `images/time/0-9, colon` | IMG_TIME |
| `seconds=style` | `images/sec/0-9`; HH:MM + seconds are centred on `time`'s centre, seconds on the same baseline | IMG_TIME (`second_*`, `second_follow: 0`) |
| `heart=(style, center)` | `ic_heart.png` (red heart outlined in the text colour), `num_<style>/0-9, empty` | IMG + TEXT_IMG `data_type.HEART` |
| `steps=(style, center)` | `ic_steps.png` (footprint or paw), `num_<style>/0-9, empty` | IMG + TEXT_IMG `data_type.STEP` |
| `weather=(side, center)` | `images/weather/0-28.png`: 29 icons drawn by `weather_icon()` (index = Zepp weather code, names in `WEATHER_NAMES`); sheet `weather_icons.png` | IMG_LEVEL `data_type.WEATHER_CURRENT` |
| `temperature=(style, center)` | `temp_<style>/0-9, minus, degree, empty`; box wide enough for `-000°`, text centred | TEXT_IMG `WEATHER_CURRENT` |
| `date=(style, center)` | `images/date/`, `week_en/sc/tc/` | IMG_WEEK + IMG_DATE |
| `veils=[...]` | veils painted into `bg.png`, three shapes (below) | — |
| `hands=True` | `images/hands/`, golden hour marks in the background, `hands_aod/`, `aod_indices.png` | TIME_POINTER, IMG |
| `aod_time`, `aod_date` | `time_aod/`, `date_aod/`, `week_*_aod/` | as above, `ONLY_AOD` |
| `aod_decoration=dict(center, shape, color)` | `aod_decoration.png`: outlined `star` or `dot` | IMG `ONLY_AOD` |
| `snowfall=dict(...)` | `images/snow/snow_0..N-1.png` | IMG_ANIM |
| `flame=dict(...)` | `images/flame/flame_0..N-1.png` | IMG_ANIM |
| `twinkle_lights=dict(...)` | `images/twinkle_lights/…` | IMG_ANIM in `LAYOUT.animations` |
| `window_glow=dict(...)` | `images/window_glow/…` | IMG_ANIM in `LAYOUT.animations` |
| `zzz=dict(...)` | `images/zzz/…` | IMG_ANIM in `LAYOUT.animations` |

Previews show 72 bpm, 8532 steps, weather icon 6 (light snow) and -2° (`HEALTH`,
`WEATHER_SAMPLE`). Heart and steps: icon + number left-aligned in a 3-digit (heart) or 5-digit
(steps) box; the group is centred when the number has all its digits. `empty.png` (`--`) is the
`invalid_image`.

Veil shapes (all with `color` RGB and `alpha` 0-1):
- ellipse: `dict(DARK_VEIL, center=(x, y), radii=(rx, ry))`, with `blur` (px);
- band: `dict(color=..., start=y0, end=y1, alpha=...)`, opacity 0 at row `start` and full from
  row `end` to the edge (`start > end` band at the top, `start < end` at the bottom), smoothstep ramp;
- panel: `dict(color=..., box=(x0, y0, x1, y1), radius=..., alpha=..., border=RGBA, width=px)`,
  sharp rounded rectangle with an optional border line.

The veil follows the text colour: light text → dark veil, dark text → light veil. Panels are the
most readable choice on busy pictures.

### Animations (active screen only, never in AOD)

All accept `frames`, `fps`, `seed` (random seed). Panel boxes (+3 px) are always left untouched.

| Key | Parameters | Effect |
| --- | --- | --- |
| `snowfall` | `flakes` (70), `fall` px per cycle (90) | flakes falling on transparent W × W frames, perfect loop |
| `flame` | `center` of the flame, `box` crop (opaque) | the light around the flame pulses; the flame itself is not recoloured (it would look flat) |
| `twinkle_lights` | `zone` box, `skip=[(x, y, r)]`, `threshold` (165), `blue_max` (125), `contrast` (25), `distance` (6), `groups` (3), `dim` (0.72), `core` (0.85), `glow` (0.4), `star=dict(center, radius, strength)` | finds warm light dots by itself (local maxima of `min(R,G) - 0.55·B` above `threshold`, brighter than a 5 px ring by `contrast`); groups light up in turn; prints how many it found |
| `window_glow` | `lights=[((x, y), r), ...]`, `threshold` (110), `amplitude` (0.45), `halo` (5), `glow` (0.9) | warm bright pixels inside each disc dim (redder) and revive with a halo, fireplace-like, each light with its own rhythm |
| `zzz` | `start`, `end`, `sizes=(min, max)`, `letters` (3), `sway`, `tilt`, `font`, `color`, `border_color`, `outline` | Z letters rising from `start` to `end`, growing and fading |

`twinkle_lights`, `window_glow` and `zzz` are **overlays**: for every frame the generator
computes the wanted image and `layer_over()` derives a transparent PNG with the smallest alpha
per pixel (0 where nothing changes), cropped on the box common to all frames. They go to
`LAYOUT.animations` (list, order = drawing order), after `flame` and `snow`.

Tuning `twinkle_lights`: too few lights → lower `threshold` or `contrast`; ornaments taken as
lights (stars, golden decorations, edges) → add circles to `skip`. A wide halo looks milky:
keep a sharp `core` and a warm `glow`.

## Adding a new element (e.g. battery)

1. **Docs**: read the widget page (see `zepp-os.md`, "Widgets not used yet") and an official sample.
2. **Generator**: in `build()` create the images in `out["img"]["<folder>"]` and the coordinates
   in `out["layout"]["<key>"]`; in `render()` draw the element so previews show it; add the
   variant key to `VARIANT_KEYS` and to the table above.
3. **index.js** of the project (and `templates/watchface/index.js`):
   `if (LAYOUT.<key>) ui.createWidget(...)` with `px()` on every coordinate.
4. **smoke_test.mjs**: add a check if the widget has its own rules (number of images, etc.).
5. **References**: document the widget in `zepp-os.md` (verified properties, source, what is
   still to test on a watch).

## Readability (measured)

On a 466 px / ~33.5 mm screen (~350 ppi) a 28 px size gives digits ~1.4 mm tall: too small on a
busy picture. What works: a condensed DIN-like font (the bundled Barlow Semi Condensed), time
~80–100 px, date and data ~30–40 px, text on panels or bands rather than on small ellipses.
Always judge with `real_size.png` as well as with the large previews.

## Pillow and font pitfalls (measured)

- **No raqm** in most Pillow builds: OpenType features such as `lnum` (lining digits) are
  ignored. Fonts with old-style digits (Candara, Georgia, Constantia, Corbel) put 3, 4, 5, 7, 9
  below the baseline: avoid them.
- **Tabular digits**: Pillow sizes the cell on the font advance. `glyphs()` crops all digits on
  the common ink box, so they keep equal widths and stay centred without extra spacing.
- **Variable fonts**: pick the instance with `FONT_VARIATION` (e.g. `"Bold SemiCondensed"` for
  Windows' `bahnschrift.ttf`; `set_variation_by_name`, no raqm needed).
- **Supersampling** `SS = 4`: drawing at 4× then LANCZOS downscale. Intermediate sizes are
  multiples of `SS`.
- **CJK**: weekdays in Chinese need a CJK font (bundled subsets, or e.g. `msyhbd.ttc` /
  `msjhbd.ttc` on Windows). A Latin font draws boxes: always look at `week_sc/tc`.
- **Background**: crop on the circle, LANCZOS resize to `W`, `UnsharpMask(1.0, 40, 2)`.
  Transparent images are flattened on black. If the circle is too large a crescent of the
  original background shows on the edge: measure again with `measure_circle.py`.
- **Hands**: `hand()` makes odd-width images and returns the pivot `(posX, posY)`. Do not resize
  hand PNGs by hand.
