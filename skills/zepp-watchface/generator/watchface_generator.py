#!/usr/bin/env python3
"""
Generate the graphics, previews and layout of a Zepp OS watch face from a config file.

A watch face is described by a Python config file (image, usable circle, Zeus project folder,
text styles, variants). The config is executed inside this module, so it can use the colours,
veils and helpers defined here and override any default (even a function such as background()).
Every path in the config is relative to the config file itself.

Usage:
    python watchface_generator.py --config watchfaces/my_face.py --previews-only
    python watchface_generator.py --config watchfaces/my_face.py --variant analog

Output:
    <PREVIEWS>/                               previews of every variant (default: previews/<Project>)
    <PROJECT>/assets/<TARGET>.r/images/       graphics of the chosen variant
    <PROJECT>/watchface/layout.js             coordinates of the chosen variant
"""
from __future__ import annotations

import argparse
import datetime as dt
import math
import random
import shutil
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fonts  # noqa: E402
from fonts import FontNotFoundError  # noqa: E402

# --------------------------------------------------------------------------- set by the config
IMAGE: Path              # source image (relative to the config file)
PROJECT: Path            # Zeus project folder (relative to the config file)
IMAGE_CENTER: tuple[int, int]   # centre and radius of the usable circle in the image,
IMAGE_RADIUS: int               # measured with scripts/measure_circle.py
STYLES: dict
VARIANTS: dict
DEFAULT_VARIANT: str
REQUIRED = ("IMAGE", "PROJECT", "IMAGE_CENTER", "IMAGE_RADIUS", "STYLES", "VARIANTS", "DEFAULT_VARIANT")

TARGET = "active2"       # target name in app.json -> assets/<TARGET>.r/
PREVIEWS = None          # previews folder; None -> previews/<PROJECT name>
DEVICE = "Amazfit Active 2"
CONFIG_DIR: Path
IMG_DIR: Path
PREVIEW_DIR: Path

# --------------------------------------------------------------------------- display
W = 466                  # screen side in px = designWidth in app.json (Active 2 Round)
CX = CY = W // 2         # rotation centre of the hands (recomputed after the config)
PREVIEW_SIZE = 314       # preview.png required by Zepp (Active 2)
LARGE_PREVIEW_SIZE = 360 # preview_360x360.png in <PREVIEWS> (applied variant, for the store)
SS = 4                   # supersampling: draw at 4x and scale down (smooth edges)
DIAMETER_MM = 33.5       # physical display diameter, for real_size.png

# --------------------------------------------------------------------------- colours (RGBA)
CREAM = (255, 246, 224, 255)
LIGHT_GOLD = (255, 233, 168, 255)
GOLD = (232, 172, 58, 255)
BROWN = (59, 35, 0, 255)
NIGHT_BLUE = (22, 34, 86, 255)
RED = (206, 28, 40, 255)
WHITE = (255, 255, 255, 255)
BLACK = (0, 0, 0)

# --------------------------------------------------------------------------- text
WEEKDAYS = {
    # IMG_WEEK: index 1 = Monday ... 7 = Sunday.
    # week_en is shown for every non-Chinese system language (a config can change it, e.g.
    # WEEKDAYS = dict(WEEKDAYS, en=["LUN", "MAR", "MER", "GIO", "VEN", "SAB", "DOM"])).
    "en": ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"],
    "sc": ["周一", "周二", "周三", "周四", "周五", "周六", "周日"],
    "tc": ["週一", "週二", "週三", "週四", "週五", "週六", "週日"],
}
FONT = fonts.DEFAULT_FONT          # file name (bundled or system font) or path
FONT_VARIATION = None              # named instance of a variable font, e.g. "Bold SemiCondensed"
CJK_FONTS = dict(fonts.CJK_FONTS)  # fonts for week_sc / week_tc

# Text styles (STYLES) and variants (VARIANTS) live in the config.
# Style keys: size, fill, stroke, stroke_fill, spacing, glow/glow_alpha/glow_r/glow_spread
# (soft halo under the text), icon, outline_only (AOD), font, font_variation.


# =========================================================================== helpers
def font(name, size: int, variation: str | None = None):
    return fonts.load_font(name, size, variation)


def multiple(v: float, m: int = SS) -> int:
    """Round up to a multiple of m (sizes divisible by SS)."""
    return int(math.ceil(v / m) * m)


def downscale(im: Image.Image) -> Image.Image:
    return im.resize((im.width // SS, im.height // SS), Image.LANCZOS)


def glow(im: Image.Image, st: dict) -> Image.Image:
    """Add a soft halo under the drawing (readability on top of the image)."""
    r = st.get("glow_r", 0)
    if not r:
        return im
    a = im.getchannel("A")
    spread = st.get("glow_spread", 0) * SS
    if spread:
        a = a.filter(ImageFilter.GaussianBlur(spread)).point(lambda v: 255 if v > 8 else 0)
    a = a.filter(ImageFilter.GaussianBlur(r * SS))
    a = a.point(lambda v: v * st["glow_alpha"] // 255)
    under = Image.new("RGBA", im.size, st["glow"] + (0,))
    under.putalpha(a)
    return Image.alpha_composite(under, im)


def padding(st: dict) -> int:
    """Room around a glyph for the halo (the stroke is already in the bounding box)."""
    return st.get("glow_r", 0) * 2 + st.get("glow_spread", 0) + 1


def glyphs(texts: list[str], st: dict, font_name=None, tabular: bool = True,
           width: int | None = None, height: int | None = None,
           center_v: bool = False) -> dict[str, Image.Image]:
    """
    Draw each text into a transparent RGBA image.
    All images of a series share height and baseline (required by IMG_TIME / IMG_DATE).
    With tabular=True they also share width, so digits do not "dance" when they change.
    """
    if font_name is None:          # Latin font: the style's own, otherwise the watch face's
        font_name = st.get("font", FONT)
        variation = st.get("font_variation", FONT_VARIATION if font_name == FONT else None)
    else:
        variation = None
    f = font(font_name, st["size"] * SS, variation)
    s = st.get("stroke", 0) * SS
    pad = padding(st) * SS
    anchor = "mm" if center_v else "ls"
    box = {t: f.getbbox(t, stroke_width=s, anchor=anchor) for t in texts}
    top = min(b[1] for b in box.values())
    bottom = max(b[3] for b in box.values())
    cell = max(b[2] - b[0] for b in box.values())
    h = multiple(height * SS if height else bottom - top + 2 * pad)
    result = {}
    for t in texts:
        b = box[t]
        wide = width * SS if width else (cell + 2 * pad if tabular else b[2] - b[0] + 2 * pad)
        w = multiple(wide)
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        x = (w - (b[2] - b[0])) / 2 - b[0]
        y = h / 2 if center_v else (h - (bottom - top)) / 2 - top
        if st.get("outline_only"):
            d.text((x, y), t, font=f, anchor=anchor, fill=st["stroke_fill"], stroke_width=s,
                   stroke_fill=st["stroke_fill"])
            d.text((x, y), t, font=f, anchor=anchor, fill=(0, 0, 0, 0))
        else:
            d.text((x, y), t, font=f, anchor=anchor, fill=st["fill"], stroke_width=s,
                   stroke_fill=st.get("stroke_fill"))
        result[t] = glow(im, st)
    if tabular and not width:
        # Pillow without raqm sizes the cell on the font advance: crop every glyph on the
        # common ink box instead (they stay tabular and centred, without extra spacing).
        sx = [im.getchannel("A").point(lambda v: 255 if v > 6 else 0).getbbox() for im in result.values()]
        x0 = min(b[0] for b in sx if b)
        x1 = max(b[2] for b in sx if b)
        x0 = max(0, x0 - (x0 % SS))
        x1 = multiple(x1)
        result = {t: im.crop((x0, 0, x1, im.height)) for t, im in result.items()}
    return {t: downscale(im) for t, im in result.items()}


# =========================================================================== background
def background() -> Image.Image:
    """Crop the usable circle of IMAGE, resize to W x W and sharpen a little. A config may override it."""
    src = Image.open(IMAGE)
    if src.mode in ("RGBA", "LA", "P"):
        src = src.convert("RGBA")
        flat = Image.new("RGBA", src.size, (0, 0, 0, 255))
        src = Image.alpha_composite(flat, src)
    src = src.convert("RGB")
    cx, cy = IMAGE_CENTER
    r = IMAGE_RADIUS
    bg = src.crop((cx - r, cy - r, cx + r, cy + r)).resize((W, W), Image.LANCZOS)
    return bg.filter(ImageFilter.UnsharpMask(radius=1.0, percent=40, threshold=2))


def band_mask(start: int, end: int, alpha: float) -> Image.Image:
    """
    Soft horizontal band: opacity 0 at row 'start', full (alpha) from row 'end' to the edge.
    start > end = band at the top, start < end = band at the bottom. Smoothstep ramp.
    """
    values = []
    for y in range(W):
        t = min(1.0, max(0.0, (y - start) / (end - start)))
        values.append(int(255 * alpha * t * t * (3 - 2 * t)))
    column = Image.new("L", (1, W))
    column.putdata(values)
    return column.resize((W, W), Image.NEAREST)


def with_veils(bg: Image.Image, veils: list[dict]) -> Image.Image:
    """
    Paint veils into the background where the text will go: dark on dark areas, light on light.
    A veil is a soft ellipse (center, radii), a horizontal band (start, end) or a rounded
    panel (box=(x0, y0, x1, y1), radius, border=colour, width).
    Digits stay readable without a wide halo (which would space them too much).
    """
    out = bg.convert("RGBA")
    for v in veils:
        if "box" in v:
            m = Image.new("L", (W * SS, W * SS), 0)
            box = [c * SS for c in v["box"]]
            ImageDraw.Draw(m).rounded_rectangle(box, radius=v.get("radius", 16) * SS,
                                                fill=int(255 * v["alpha"]))
            m = downscale(m)
            if v.get("blur"):
                m = m.filter(ImageFilter.GaussianBlur(v["blur"]))
            layer = Image.new("RGBA", (W, W), tuple(v["color"]) + (0,))
            layer.putalpha(m)
            out = Image.alpha_composite(out, layer)
            if v.get("border"):
                line = Image.new("RGBA", (W * SS, W * SS), (0, 0, 0, 0))
                ImageDraw.Draw(line).rounded_rectangle(box, radius=v.get("radius", 16) * SS,
                                                       outline=tuple(v["border"]), width=int(v.get("width", 1.5) * SS))
                out = Image.alpha_composite(out, downscale(line))
            continue
        if "start" in v:
            m = band_mask(v["start"], v["end"], v["alpha"])
        else:
            (cx, cy), (rx, ry) = v["center"], v["radii"]
            m = Image.new("L", (W, W), 0)
            ImageDraw.Draw(m).ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=int(255 * v["alpha"]))
            m = m.filter(ImageFilter.GaussianBlur(v.get("blur", 0)))
        layer = Image.new("RGBA", (W, W), tuple(v["color"]) + (0,))
        layer.putalpha(m)
        out = Image.alpha_composite(out, layer)
    return out.convert("RGB")


def aod_decoration(shape: str = "star", color=(255, 214, 120, 255)) -> Image.Image:
    """Small outlined decoration for the Always-On screen: 'star' or 'dot' (41 x 41)."""
    side = 41
    im = Image.new("RGBA", (side * SS, side * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = side * SS / 2
    if shape == "dot":
        r = 8 * SS
        d.ellipse((c - r, c - r, c + r, c + r), outline=color, width=int(2 * SS))
        return downscale(im)
    if shape != "star":
        raise ConfigError(f"aod_decoration: unknown shape '{shape}' (use 'star' or 'dot')")
    points = []
    for i in range(10):
        r = (18 if i % 2 == 0 else 8) * SS
        a = math.radians(-90 + i * 36)
        points.append((c + r * math.cos(a), c + r * math.sin(a)))
    d.polygon(points, outline=color, width=int(2 * SS))
    return downscale(im)


def heart_icon(side: int, border) -> Image.Image:
    """Red heart (heart rate) outlined in the text colour: stands out on light and dark veils."""
    im = Image.new("RGBA", (side * SS, side * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = side * SS / 2

    def shape(scale):
        points = []
        for i in range(120):
            t = 2 * math.pi * i / 120
            x = 16 * math.sin(t) ** 3
            y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
            points.append((c + x * scale, c + (y + 1.5) * scale))
        return points

    full = (side / 2 - 0.5) / 16.5 * SS
    d.polygon(shape(full), fill=border)
    d.polygon(shape(full - 1.6 * SS / 16), fill=RED)
    return downscale(im)


def paw_icon(side: int, color) -> Image.Image:
    """Cat paw print (steps): pad + four toes."""
    im = Image.new("RGBA", (side * SS, side * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    u = side * SS / 24          # drawn on a 24 x 24 grid

    def oval(cx, cy, rx, ry):
        d.ellipse((cx * u - rx * u, cy * u - ry * u, cx * u + rx * u, cy * u + ry * u), fill=color)

    oval(12, 16.2, 6.6, 5.4)                      # pad
    for cx, cy in ((4.2, 10.2), (9.0, 5.2), (15.0, 5.2), (19.8, 10.2)):
        oval(cx, cy, 2.7, 3.4)                     # toes
    return downscale(im)


def footprint_icon(side: int, color) -> Image.Image:
    """Two shoe prints (steps): sole + heel, one lower-left and one upper-right."""
    im = Image.new("RGBA", (side * SS, side * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    u = side * SS / 24          # drawn on a 24 x 24 grid

    def oval(cx, cy, rx, ry):
        d.ellipse(((cx - rx) * u, (cy - ry) * u, (cx + rx) * u, (cy + ry) * u), fill=color)

    for x, y in ((6.6, 10.0), (17.4, 3.4)):
        oval(x, y + 2.8, 4.4, 5.8)                 # sole
        oval(x - 0.2, y + 11.4, 3.4, 2.9)          # heel
    return downscale(im)


# --------------------------------------------------------------------------- weather
# Zepp weather icon indices (watch face spec v3, "Type data" table, weather row):
# image N of IMG_LEVEL must match code N. 29 images, 0..28.
WEATHER_NAMES = [
    "cloudy", "showers", "snow showers", "sunny", "overcast", "light rain",
    "light snow", "moderate rain", "moderate snow", "heavy snow", "heavy rain",
    "sandstorm", "sleet", "fog", "haze", "thunderstorm", "snowstorm",
    "floating dust", "extreme rainstorm", "rain and hail", "thunderstorm with hail",
    "heavy rainstorm", "dust", "heavy sandstorm", "rainstorm",
    "unknown", "cloudy night", "showers at night", "clear night",
]
# code -> what to draw: sky (sun/moon), cloud (light/dark/double),
# rain/snow/hail (how many drops), lightning, lines (fog, haze, sand)
WEATHER_SPEC = {
    0: dict(sky="sun", cloud="light"),
    1: dict(sky="sun", cloud="light", rain=2),
    2: dict(sky="sun", cloud="light", snow=2),
    3: dict(sky="full_sun"),
    4: dict(cloud="double"),
    5: dict(cloud="light", rain=2),
    6: dict(cloud="light", snow=2),
    7: dict(cloud="light", rain=3),
    8: dict(cloud="light", snow=3),
    9: dict(cloud="dark", snow=4),
    10: dict(cloud="dark", rain=4),
    11: dict(lines="sand", swirl=True),
    12: dict(cloud="light", rain=1, snow=2),
    13: dict(cloud="light", lines="fog"),
    14: dict(sky="sun", lines="haze"),
    15: dict(cloud="dark", lightning=True, rain=2),
    16: dict(cloud="dark", snow=5),
    17: dict(lines="dust"),
    18: dict(cloud="dark", rain=6),
    19: dict(cloud="light", rain=2, hail=2),
    20: dict(cloud="dark", lightning=True, hail=2),
    21: dict(cloud="dark", rain=5),
    22: dict(lines="sand"),
    23: dict(lines="sand", swirl=True, strong=True),
    24: dict(cloud="dark", rain=4, gust=True),
    25: dict(cloud="light", unknown=True),
    26: dict(sky="moon", cloud="light"),
    27: dict(sky="moon", cloud="light", rain=2),
    28: dict(sky="full_moon"),
}


def weather_icon(code: int, side: int) -> Image.Image:
    """Colour weather icon drawn on a 24 x 24 grid (dark outline: stands out on a panel)."""
    s = WEATHER_SPEC[code]
    im = Image.new("RGBA", (side * SS, side * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    u = side * SS / 24
    outline = (10, 14, 34, 255)
    sun, rays = (255, 196, 60, 255), (255, 214, 110, 255)
    moon = (255, 238, 190, 255)
    drop, flake, sand = (110, 190, 255, 255), (235, 245, 255, 255), (222, 170, 96, 255)
    falling = any(k in s for k in ("rain", "snow", "hail", "lightning", "unknown"))

    def circle(cx, cy, r, color):
        d.ellipse(((cx - r) * u, (cy - r) * u, (cx + r) * u, (cy + r) * u), fill=color)

    def draw_sun(cx, cy, r, n_rays=8):
        for i in range(n_rays):
            a = 2 * math.pi * i / n_rays
            p0 = ((cx + math.cos(a) * (r + 1.4)) * u, (cy + math.sin(a) * (r + 1.4)) * u)
            p1 = ((cx + math.cos(a) * (r + 3.4)) * u, (cy + math.sin(a) * (r + 3.4)) * u)
            d.line((p0, p1), fill=rays, width=round(1.6 * u))
        circle(cx, cy, r, sun)

    def draw_moon(cx, cy, r):
        circle(cx, cy, r, moon)
        circle(cx + r * 0.62, cy - r * 0.42, r * 0.72, (0, 0, 0, 0))

    def cloud(cx, cy, k, color):
        parts = [(-4.6, 1.2, 3.6), (-0.6, -1.6, 5.0), (4.4, 0.6, 4.0)]
        for grow, col in ((0.9, outline), (0, color)):
            for dx, dy, r in parts:
                circle(cx + dx * k, cy + dy * k, r * k + grow, col)
            d.rounded_rectangle(((cx - 8.2 * k - grow) * u, (cy + 0.6 * k - grow) * u,
                                 (cx + 8.4 * k + grow) * u, (cy + 4.6 * k + grow) * u),
                                radius=2.2 * k * u, fill=col)

    # sky behind the cloud
    sky = s.get("sky")
    if sky == "full_sun":
        draw_sun(12, 12, 5.2, 12)
    elif sky == "full_moon":
        draw_moon(12, 12, 8.0)
    elif sky == "sun":
        if "lines" in s:
            draw_sun(12, 9, 4.6, 10)
        else:
            draw_sun(16.0, 5.6 if falling else 7.2, 3.4)
    elif sky == "moon":
        draw_moon(16.2, 5.8 if falling else 7.4, 5.0)

    # cloud: higher when something falls below it; smaller and lower-left with sun/moon
    yc = 8.4 if falling else 10.6
    k = 1.0
    if sky in ("sun", "moon") and "lines" not in s:
        k, yc = 0.86, yc + (1.6 if falling else 3.2)
    kind = s.get("cloud")
    if kind == "double":
        cloud(14.4, 7.6, 0.75, (150, 160, 182, 255))
        cloud(10.6, 12.6, 1.0, (222, 228, 240, 255))
    elif kind == "dark":
        cloud(12, yc, k, (150, 160, 182, 255))
    elif kind == "light":
        cloud(10.2 if k < 1 else 12, yc, k, (236, 240, 248, 255))

    # below the cloud
    if "rain" in s:
        n = s["rain"]
        xs = [12 + (i - (n - 1) / 2) * (min(4.2, 15 / max(n, 1))) for i in range(n)]
        if s.get("lightning"):
            xs = [6.0, 18.4][:n]
        for i, x in enumerate(xs):
            y0 = 15.6 + (i % 2) * 1.6
            length = 4.2 if s.get("gust") or n >= 5 else 3.4
            d.line(((x + 0.9) * u, y0 * u, (x - 0.9) * u, (y0 + length) * u), fill=drop, width=round(1.7 * u))
    if "snow" in s:
        n = s["snow"]
        off = 1.4 if "rain" in s else 0
        xs = [12 + off + (i - (n - 1) / 2) * min(4.4, 16 / max(n, 1)) for i in range(n)]
        for i, x in enumerate(xs):
            y = 17.4 + (i % 2) * 2.4 + (0.6 if "rain" in s else 0)
            for a in (90, 30, 150):
                r = math.radians(a)
                dx, dy = math.cos(r) * 2.0, math.sin(r) * 2.0
                d.line(((x - dx) * u, (y - dy) * u, (x + dx) * u, (y + dy) * u), fill=flake, width=round(1.2 * u))
    if "hail" in s:
        for i in range(s["hail"]):
            x = 15.4 + i * 3.2 if "rain" in s else 8.6 + i * 7
            circle(x, 18.6 + (i % 2) * 1.8, 1.25, (245, 250, 255, 255))
    if s.get("lightning"):
        points = [(12.6, 13.0), (9.4, 18.2), (11.8, 18.2), (10.4, 23.0), (15.4, 16.6), (12.8, 16.6), (14.6, 13.0)]
        d.polygon([(x * u, y * u) for x, y in points], fill=(255, 220, 60, 255), outline=outline)
    if s.get("unknown"):
        f = font(FONT, round(9 * u), FONT_VARIATION)
        d.text((12 * u, 19.4 * u), "?", font=f, anchor="mm", fill=(236, 240, 248, 255))

    # horizontal lines: fog, haze, sand, dust
    lines = s.get("lines")
    if lines == "fog":
        for i, (x0, x1) in enumerate(((4, 20), (6, 18), (4, 17))):
            y = 16.0 + i * 2.8
            d.line((x0 * u, y * u, x1 * u, y * u), fill=(215, 222, 236, 255), width=round(1.6 * u))
    elif lines == "haze":
        for i, (x0, x1) in enumerate(((3, 21), (5, 19), (3, 17))):
            y = 15.6 + i * 3.0
            d.line((x0 * u, y * u, x1 * u, y * u), fill=(205, 196, 170, 255), width=round(1.6 * u))
    elif lines in ("sand", "dust"):
        color = sand if lines == "sand" else (196, 160, 120, 255)
        n = 4 if s.get("strong") else 3
        for i in range(n):
            y = 6.5 + i * (13 / (n - 1)) if n > 1 else 12
            x0, x1 = 2.5 + (i % 2) * 2, 21.5 - ((i + 1) % 2) * 3
            points = [((x0 + (x1 - x0) * t / 12) * u, (y + math.sin(t / 12 * 2 * math.pi) * 1.1) * u)
                      for t in range(13)]
            d.line(points, fill=color, width=round((2.0 if s.get("strong") else 1.6) * u), joint="curve")
        if s.get("swirl"):
            d.arc((14.5 * u, 3.5 * u, 21.5 * u, 10.5 * u), 200, 520, fill=color, width=round(1.6 * u))
        if lines == "dust":
            for x, y in ((5, 20.5), (10, 21.8), (15, 20.3), (19, 22)):
                circle(x, y, 1.0, color)
    return downscale(im)


# --------------------------------------------------------------------------- animations (IMG_ANIM)
def snowfall_frames(cfg: dict, exclude: list) -> list[Image.Image]:
    """
    Falling flakes on transparent W x W frames, in a perfect loop: each flake travels 'fall' px
    per cycle and fades in/out (alpha sin(pi t)) with a random phase.
    'exclude' = panel boxes: no snow is drawn there (texts stay clean).
    """
    n = cfg.get("frames", 24)
    rnd = random.Random(cfg.get("seed", 7))
    flakes = []
    for _ in range(cfg.get("flakes", 70)):
        depth = rnd.random()                                   # 0 far, 1 near
        flakes.append(dict(
            x=rnd.uniform(0, W), y=rnd.uniform(-40, W - 40), phase=rnd.random(),
            r=1.6 + 2.6 * depth, fall=cfg.get("fall", 90) * (0.6 + 0.8 * depth),
            sway=rnd.uniform(3, 9), alpha=int(190 + 65 * depth), wave=rnd.random(),
        ))
    m_excl = Image.new("L", (W * SS, W * SS), 255)
    de = ImageDraw.Draw(m_excl)
    for x0, y0, x1, y1 in exclude:
        de.rounded_rectangle(((x0 - 3) * SS, (y0 - 3) * SS, (x1 + 3) * SS, (y1 + 3) * SS), radius=16 * SS, fill=0)
    m_excl = downscale(m_excl)
    out = []
    for f in range(n):
        im = Image.new("RGBA", (W * SS, W * SS), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for k in flakes:
            t = (f / n + k["phase"]) % 1.0
            a = int(k["alpha"] * math.sin(math.pi * t) ** 0.6)
            if a < 8:
                continue
            x = k["x"] + k["sway"] * math.sin(2 * math.pi * (t + k["wave"]))
            y = k["y"] + k["fall"] * t
            r = k["r"]
            d.ellipse(((x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS), fill=(255, 255, 255, a))
        im = downscale(im).filter(ImageFilter.GaussianBlur(0.4))
        alpha = Image.composite(im.getchannel("A"), Image.new("L", (W, W), 0), m_excl)
        im.putalpha(alpha)
        out.append(im)
    return out


def flame_frames(bg: Image.Image, cfg: dict) -> tuple[list[Image.Image], list[int]]:
    """
    Flickering candle/lantern light: opaque crops of the background around the flame ('box');
    the light around the flame dims and revives in a loop (sum of sines at integer frequencies).
    The flame itself is left untouched: recolouring it makes it look flat.
    """
    n = cfg.get("frames", 12)
    x0, y0, x1, y1 = cfg["box"]
    cx, cy = cfg["center"]
    base = bg.convert("RGB").crop((x0, y0, x1, y1))
    w, h = base.size
    gy, gx = np.mgrid[0:h, 0:w].astype(float)
    arr = np.asarray(base).astype(float) / 255
    rnd = random.Random(cfg.get("seed", 3))
    phases = [rnd.uniform(0, 2 * math.pi) for _ in range(3)]
    # the flame (almost white pixels near the centre) stays as it is: the light around flickers
    d2 = (gx - (cx - x0)) ** 2 + ((gy - (cy - y0)) * 0.8) ** 2
    white = np.clip((arr.min(axis=2) - 0.62) / 0.25, 0, 1)
    flame = (white * np.exp(-d2 / (2 * 16.0 ** 2)))[..., None]
    halo = np.exp(-d2 / (2 * 26.0 ** 2))[..., None] * (1 - 0.85 * flame)
    weight = np.clip(1 - np.sqrt(d2) / (min(w, h) / 2), 0, 1)[..., None] ** 0.35
    out = []
    for f in range(n):
        t = 2 * math.pi * f / n
        i = 0.5 + 0.28 * math.sin(t + phases[0]) + 0.14 * math.sin(3 * t + phases[1]) + 0.08 * math.sin(5 * t + phases[2])
        # light dimming (and warming) or reviving around the flame
        g = arr * (1 - halo * (1 - i) * np.array([0.18, 0.34, 0.50]))
        g = 1 - (1 - g) * (1 - np.array([1.0, 0.78, 0.40]) * halo * 0.30 * i)
        # the effect fades to zero towards the crop edge: no step on the background
        g = arr + (g - arr) * weight
        out.append(Image.fromarray((np.clip(g, 0, 1) * 255).astype("uint8"), "RGB"))
    return out, [x0, y0, w, h]


# Overlay animations (twinkle_lights, window_glow, zzz): every frame is a transparent PNG that
# covers only the pixels that change; the box is the smallest one containing all frames.
WARM = np.array([1.0, 0.86, 0.52])        # colour of the added light (screen blend)
LIGHT_CORE = np.array([1.0, 0.97, 0.80])  # lit bulb: almost white
LIGHT_GLOW = np.array([1.0, 0.72, 0.28])  # halo around it: orange, not milky


def smoothstep(a: float, b: float, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def free_mask(exclude: list, margin_px: int = 3) -> np.ndarray:
    """W x W float: 1 where an animation may draw, 0 on the panels (box) and around their border."""
    m = Image.new("L", (W * SS, W * SS), 255)
    d = ImageDraw.Draw(m)
    for x0, y0, x1, y1 in exclude:
        d.rounded_rectangle(((x0 - margin_px) * SS, (y0 - margin_px) * SS,
                             (x1 + margin_px) * SS, (y1 + margin_px) * SS), radius=16 * SS, fill=0)
    return np.asarray(downscale(m)).astype(float) / 255


def layer_over(base: np.ndarray, target: np.ndarray) -> np.ndarray:
    """
    RGBA float (0..1) that, drawn over 'base', gives 'target' (both H x W x 3, 0..1).
    Each pixel uses the smallest alpha (0 where nothing changes, rounded up to 1/255)
    and the colour that reaches the target exactly with that alpha.
    """
    d = target - base
    up = np.where(d > 0, d / np.maximum(1 - base, 1e-6), 0)
    down = np.where(d < 0, -d / np.maximum(base, 1e-6), 0)
    a = np.clip(np.maximum(up, down).max(axis=2), 0, 1)
    a = np.where(np.abs(d).max(axis=2) < 0.75 / 255, 0, np.ceil(a * 255 - 1e-6) / 255)
    c = np.where(a[..., None] > 0, base + d / np.maximum(a, 1e-6)[..., None], 0)
    return np.dstack([np.clip(c, 0, 1), a])


def crop_layers(layers: list[np.ndarray], name: str) -> tuple[list[Image.Image], list[int]]:
    """Crop all frames on the same minimal box (alpha > 0 in at least one frame)."""
    alpha = np.max([s[..., 3] for s in layers], axis=0)
    ys, xs = np.nonzero(alpha > 0)
    if not len(xs):
        raise ConfigError(f"animation '{name}' is empty: check its positions and the panels")
    x0, x1, y0, y1 = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1
    ims = [Image.fromarray(np.round(s[y0:y1, x0:x1] * 255).astype("uint8"), "RGBA") for s in layers]
    return ims, [x0, y0, x1 - x0, y1 - y0]


def warm_score(base: np.ndarray) -> np.ndarray:
    """0..255: high on yellow/orange lights (snow, sky and whites have too much blue)."""
    r, g, b = (base[..., i] * 255 for i in range(3))
    return np.clip(np.minimum(r, g) - 0.55 * b, 0, 255)


def blob(acc: np.ndarray, cx: float, cy: float, sigma: float, weight: float):
    """Add to 'acc' (W x W) a Gaussian centred on (cx, cy), over a 4-sigma window."""
    r = int(math.ceil(4 * sigma))
    x0, x1 = max(0, int(cx) - r), min(W, int(cx) + r + 1)
    y0, y1 = max(0, int(cy) - r), min(W, int(cy) + r + 1)
    gy, gx = np.mgrid[y0:y1, x0:x1]
    acc[y0:y1, x0:x1] += weight * np.exp(-((gx - cx) ** 2 + (gy - cy) ** 2) / (2 * sigma ** 2))


def find_lights(base: np.ndarray, free: np.ndarray, cfg: dict) -> list[tuple[int, int]]:
    """
    Small warm lights (tree lights, garlands): local maxima of the warm score inside 'zone',
    yellow enough (blue < 'blue_max'), brighter than their surroundings ('contrast') and away
    from the panels. Circles in 'skip' (x, y, r: star, golden ornaments) are excluded.
    """
    s = warm_score(base)
    peaks = np.asarray(Image.fromarray(s.astype("uint8")).filter(ImageFilter.MaxFilter(7))).astype(float)
    x0, y0, x1, y1 = cfg["zone"]
    blue = base[..., 2] * 255
    cand = []
    for y, x in np.argwhere((s >= peaks) & (s > cfg.get("threshold", 165))):
        if not (x0 <= x < x1 and y0 <= y < y1) or blue[y, x] >= cfg.get("blue_max", 125):
            continue
        if free[y, x] < 0.99:                          # the glow is cut on the panels anyway
            continue
        if any((x - sx) ** 2 + (y - sy) ** 2 < sr ** 2 for sx, sy, sr in cfg.get("skip", [])):
            continue
        ring = [s[min(W - 1, max(0, y + int(round(5 * math.sin(k * math.pi / 4))))),
                  min(W - 1, max(0, x + int(round(5 * math.cos(k * math.pi / 4)))))] for k in range(8)]
        if s[y, x] - float(np.mean(ring)) < cfg.get("contrast", 25):
            continue
        cand.append((s[y, x], int(x), int(y)))
    chosen = []
    for _, x, y in sorted(cand, reverse=True):          # brightest first, then minimum distance
        if all((x - a) ** 2 + (y - b) ** 2 >= cfg.get("distance", 6) ** 2 for a, b in chosen):
            chosen.append((x, y))
    return chosen


def twinkle_lights_frames(bg: Image.Image, cfg: dict, exclude: list) -> tuple[list[Image.Image], list[int], int]:
    """
    Blinking lights: each light belongs to one of 'groups' out-of-phase groups (they light up in
    turn); off = dark amber dot ('dim'), on = core brighter than the original ('core') with an
    orange halo ('glow'). Optional 'star' (center, radius, strength) that pulses slowly.
    """
    n = cfg.get("frames", 12)
    base = np.asarray(bg.convert("RGB")).astype(float) / 255
    free = free_mask(exclude)
    lights = find_lights(base, free, cfg)
    rnd = random.Random(cfg.get("seed", 5))
    groups = cfg.get("groups", 3)
    phases = [(rnd.randrange(groups) / groups + rnd.uniform(-0.05, 0.05)) for _ in lights]
    layers = []
    for f in range(n):
        off = np.zeros((W, W))
        core = np.zeros((W, W))
        halo = np.zeros((W, W))
        for (x, y), phase in zip(lights, phases):
            t = (f / n + phase) % 1.0
            i = float(smoothstep(0.15, 0.85, 0.5 + 0.5 * math.cos(2 * math.pi * t)))
            blob(off, x, y, cfg.get("sigma_off", 2.4), 1 - i)
            blob(core, x, y, cfg.get("sigma_core", 1.5), i)
            blob(halo, x, y, cfg.get("sigma_glow", 4.0), i)
        if "star" in cfg:
            (sx, sy), r = cfg["star"]["center"], cfg["star"]["radius"]
            i = 0.5 + 0.5 * math.sin(2 * math.pi * f / n)
            blob(halo, sx, sy, r * 0.55, cfg["star"].get("strength", 1.2) * i)
        off, core, halo = (np.clip(m, 0, 1)[..., None] for m in (off, core, halo))
        g = base * (1 - cfg.get("dim", 0.72) * off * np.array([0.85, 1.0, 1.0]))
        g = 1 - (1 - g) * (1 - LIGHT_CORE * cfg.get("core", 0.85) * core)
        g = 1 - (1 - g) * (1 - LIGHT_GLOW * cfg.get("glow", 0.4) * halo)
        g = base + (g - base) * free[..., None]
        layers.append(layer_over(base, g))
    ims, box = crop_layers(layers, "twinkle_lights")
    return ims, box, len(lights)


def window_glow_frames(bg: Image.Image, cfg: dict, exclude: list) -> tuple[list[Image.Image], list[int]]:
    """
    Window/lamp light flickering like a fireplace: for every light disc (center, radius) the
    warm bright pixels dim or revive, with a halo on the surroundings. Each light has its own
    rhythm (sum of sines at integer frequencies: perfect loop).
    """
    n = cfg.get("frames", 16)
    base = np.asarray(bg.convert("RGB")).astype(float) / 255
    free = free_mask(exclude)
    light = np.clip((warm_score(base) - cfg.get("threshold", 110)) / 90, 0, 1)
    gy, gx = np.mgrid[0:W, 0:W]
    rnd = random.Random(cfg.get("seed", 11))
    windows = []
    for (cx, cy), r in cfg["lights"]:
        disc = 1 - smoothstep(r * 0.75, r * 1.25, np.sqrt((gx - cx) ** 2 + (gy - cy) ** 2))
        glass = light * disc
        halo = np.asarray(Image.fromarray((glass * 255).astype("uint8")).filter(
            ImageFilter.GaussianBlur(cfg.get("halo", 5)))).astype(float) / 255
        phases = [rnd.uniform(0, 2 * math.pi) for _ in range(4)]
        windows.append((glass, np.clip(halo * 2.2, 0, 1), phases))
    amp = cfg.get("amplitude", 0.45)
    layers = []
    for f in range(n):
        t = 2 * math.pi * f / n
        dim = np.zeros((W, W))
        rise = np.zeros((W, W))
        for glass, halo, phases in windows:
            level = 1 + amp * (0.55 * math.sin(t + phases[0]) + 0.25 * math.sin(2 * t + phases[1])
                               + 0.12 * math.sin(3 * t + phases[2]) + 0.08 * math.sin(5 * t + phases[3]))
            dim += glass * max(0.0, 1 - level)
            rise += halo * max(0.0, level - 1)
        dim = np.clip(dim, 0, 1)[..., None]
        rise = np.clip(rise, 0, 1)[..., None]
        g = base * (1 - dim * np.array([0.55, 0.85, 1.0]))          # dimming light: redder
        g = 1 - (1 - g) * (1 - WARM * cfg.get("glow", 0.9) * rise)
        g = base + (g - base) * free[..., None]
        layers.append(layer_over(base, g))
    return crop_layers(layers, "window_glow")


def zzz_frames(cfg: dict, exclude: list) -> tuple[list[Image.Image], list[int]]:
    """
    Sleeping 'Z': 'letters' out-of-phase Z rise from 'start' to 'end' swaying, grow from
    sizes[0] to sizes[1] px, fade in and out; perfect loop.
    """
    n = cfg.get("frames", 24)
    letters = cfg.get("letters", 3)
    (xa, ya), (xb, yb) = cfg["start"], cfg["end"]
    s0, s1 = cfg.get("sizes", (12, 24))
    length = math.hypot(xb - xa, yb - ya)
    nx, ny = -(yb - ya) / length, (xb - xa) / length          # perpendicular to the path
    free = free_mask(exclude)
    layers = []
    for f in range(n):
        canvas = Image.new("RGBA", (W * SS, W * SS), (0, 0, 0, 0))
        for k in range(letters):
            t = (f / n + k / letters) % 1.0
            vis = float(smoothstep(0, 0.18, t) * (1 - smoothstep(0.7, 1.0, t)))
            if vis < 0.02:
                continue
            side = s0 + (s1 - s0) * t
            wave = cfg.get("sway", 4) * math.sin(2 * math.pi * t)
            x, y = xa + (xb - xa) * t + nx * wave, ya + (yb - ya) * t + ny * wave
            fz = font(cfg.get("font", fonts.ZZZ_FONT), max(1, round(side * 1.25 * SS)))
            border = max(SS, round(side * cfg.get("outline", 0.13) * SS))
            g = Image.new("RGBA", (round(side * 3 * SS),) * 2, (0, 0, 0, 0))
            ImageDraw.Draw(g).text((g.width / 2, g.height / 2), "Z", font=fz, anchor="mm",
                                   fill=tuple(cfg.get("color", CREAM)), stroke_width=border,
                                   stroke_fill=tuple(cfg.get("border_color", NIGHT_BLUE)))
            g = g.rotate(cfg.get("tilt", 12), resample=Image.BICUBIC)
            g.putalpha(g.getchannel("A").point(lambda v, vis=vis: round(v * vis)))
            canvas.alpha_composite(g, (round(x * SS - g.width / 2), round(y * SS - g.height / 2)))
        canvas = downscale(canvas)
        a = np.asarray(canvas).astype(float) / 255
        a[..., 3] *= free
        layers.append(a)
    return crop_layers(layers, "zzz")


def round_mask(side: int) -> Image.Image:
    m = Image.new("L", (side * SS, side * SS), 0)
    ImageDraw.Draw(m).ellipse((0, 0, side * SS - 1, side * SS - 1), fill=255)
    return downscale(m)


def hour_marks(dot_color, border_color, hour_r=4.0, quarter_r=6.0, outline=1.5,
               distance=None) -> Image.Image:
    """12 hour dots along the edge (analog variants)."""
    distance = W // 2 - 14 if distance is None else distance
    im = Image.new("RGBA", (W * SS, W * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for h in range(12):
        ang = math.radians(h * 30 - 90)
        r = quarter_r if h % 3 == 0 else hour_r
        x = (CX + 0.5 + distance * math.cos(ang)) * SS
        y = (CY + 0.5 + distance * math.sin(ang)) * SS
        rr = (r + outline) * SS
        if border_color:
            d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=border_color)
        rr = r * SS
        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=dot_color)
    return downscale(im)


# =========================================================================== hands
def hand(length: int, tail: int, width: float, aod: bool = False):
    """
    Leaf-shaped hand pointing up, ready for TIME_POINTER.
    Returns (image, posX, posY): (posX, posY) is the rotation point inside the image.
    The image width is odd (Zepp requirement).
    """
    pad = 8
    half = math.ceil(width / 2) + pad
    w, h = 2 * half + 1, pad + length + tail + pad
    pos_x, pos_y = half, pad + length
    im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    px_, py_ = (pos_x + 0.5) * SS, (pos_y + 0.5) * SS

    def p(x, y):
        return (px_ + x * SS, py_ + y * SS)

    L, m = length, width / 2
    left = [p(0, tail), p(-m * 0.45, tail), p(-m * 0.75, 0), p(-m, -0.42 * L), p(0, -L)]
    right = [p(0, tail), p(m * 0.45, tail), p(m * 0.75, 0), p(m, -0.42 * L), p(0, -L)]
    shape = left[:-1] + [p(0, -L)] + right[-2::-1]
    if aod:
        d.polygon(shape, outline=WHITE, width=int(2.5 * SS))
    else:
        d.polygon(shape, fill=BROWN)                       # dark border
        inset = 1.6
        mi = m - inset
        d.polygon([p(0, tail - inset), p(-mi * 0.45, tail - inset), p(-mi * 0.75, 0),
                   p(-mi, -0.42 * L), p(0, -L + inset * 2.5)], fill=LIGHT_GOLD)
        d.polygon([p(0, tail - inset), p(mi * 0.45, tail - inset), p(mi * 0.75, 0),
                   p(mi, -0.42 * L), p(0, -L + inset * 2.5)], fill=GOLD)
        im = glow(im, dict(glow=(0, 0, 0), glow_alpha=150, glow_r=2, glow_spread=0))
    return downscale(im), pos_x, pos_y


def star(d: ImageDraw.ImageDraw, cx: float, cy: float, r: float, color, border=None, lw=0):
    points = []
    for i in range(10):
        rr = r if i % 2 == 0 else r * 0.45
        a = math.radians(-90 + i * 36)
        points.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(points, fill=color, outline=border, width=lw)


def second_hand(length=196, tail=44):
    pad = 14
    half = pad
    w, h = 2 * half + 1, pad + length + tail + pad
    pos_x, pos_y = half, pad + length
    im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, cy = (pos_x + 0.5) * SS, (pos_y + 0.5) * SS
    d.rounded_rectangle((cx - 1.5 * SS, cy - (length - 6) * SS, cx + 1.5 * SS, cy + tail * SS),
                        radius=1.5 * SS, fill=RED)
    r = 6 * SS
    d.ellipse((cx - r, cy + (tail - 6) * SS - r, cx + r, cy + (tail - 6) * SS + r), fill=RED)
    star(d, cx, cy - (length - 16) * SS, 11 * SS, GOLD, BROWN, int(1.2 * SS))
    im = glow(im, dict(glow=(0, 0, 0), glow_alpha=140, glow_r=2, glow_spread=0))
    return downscale(im), pos_x, pos_y


def hub_cap(aod: bool = False) -> Image.Image:
    """Central cap: red bead with a golden ring (31 x 31)."""
    side = 31
    im = Image.new("RGBA", (side * SS, side * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = side * SS / 2
    if aod:
        r = 8 * SS
        d.ellipse((c - r, c - r, c + r, c + r), outline=WHITE, width=int(2.5 * SS))
        return downscale(im)
    for r, col in ((13.5, BROWN), (12.5, GOLD), (10, RED)):
        d.ellipse((c - r * SS, c - r * SS, c + r * SS, c + r * SS), fill=col)
    # highlight
    r = 3.2 * SS
    hx, hy = c - 3.5 * SS, c - 3.5 * SS
    d.ellipse((hx - r, hy - r, hx + r, hy + r), fill=(255, 190, 190, 200))
    return downscale(im)


# =========================================================================== graphics per variant
def time_series(style: str) -> dict[str, Image.Image]:
    digits = glyphs([str(i) for i in range(10)], STYLES[style])
    height = next(iter(digits.values())).height
    digits["colon"] = glyphs([":"], STYLES[style], tabular=False, height=height)[":"]
    return digits


def date_series(style: str) -> dict:
    st = STYLES[style]
    digits = glyphs([str(i) for i in range(10)], st)
    h = next(iter(digits.values())).height
    week = {}
    widths = []
    for lang, names in WEEKDAYS.items():
        font_name = CJK_FONTS.get(lang)          # None = the style's Latin font
        st_l = dict(st, size=st["size"] - 2) if lang != "en" else st
        g = glyphs(names, st_l, font_name=font_name, tabular=False, height=h, center_v=lang != "en")
        week[lang] = g
        widths += [im.width for im in g.values()]
    # same width for every day and language: stable layout
    wide = max(widths)
    for lang, g in week.items():
        for k, im in g.items():
            canvas = Image.new("RGBA", (wide, h), (0, 0, 0, 0))
            canvas.paste(im, ((wide - im.width) // 2, 0))
            g[k] = canvas
    return {"digits": digits, "week": week}


def ink_bottom(im: Image.Image) -> int:
    """Bottom row of the solid ink (halo excluded): aligns series of different sizes."""
    return im.getchannel("A").point(lambda v: 255 if v > 128 else 0).getbbox()[3]


def layout_time(digits: dict, center: tuple[int, int], seconds: dict | None = None,
                seconds_spacing: int = 0) -> dict:
    """
    IMG_TIME coordinates that centre HH:MM (and the seconds, if any) on 'center'.
    The smaller seconds follow the minutes and sit on the same baseline.
    """
    wc, h = digits["0"].width, digits["0"].height
    wd = digits["colon"].width
    total = 4 * wc + wd
    if seconds:
        total += seconds_spacing + 2 * seconds["0"].width
    x = round(center[0] - total / 2)
    y = round(center[1] - h / 2)
    lay = {"x": x, "y": y, "minuteX": x + 2 * wc + wd}
    if seconds:
        lay["secondX"] = x + 4 * wc + wd + seconds_spacing
        lay["secondY"] = y + ink_bottom(digits["0"]) - ink_bottom(seconds["0"])
    return lay


# health data: variant key -> max digits, value shown in the previews
HEALTH = {
    "heart": dict(digits=3, sample=72),
    "steps": dict(digits=5, sample=8532),
}


def data_series(style: str) -> dict[str, Image.Image]:
    """Digits 0-9 for TEXT_IMG plus 'empty' (--), shown when the value is missing (invalid_image)."""
    st = STYLES[style]
    digits = glyphs([str(i) for i in range(10)], st)
    h = next(iter(digits.values())).height
    digits["empty"] = glyphs(["--"], st, tabular=False, height=h)["--"]
    return digits


STEPS_ICON = "footprint"     # "footprint" or "paw"


def data_icon(key: str, style: str, side: int) -> Image.Image:
    color = STYLES[style]["fill"]
    if key == "heart":
        return heart_icon(side, color)
    if STEPS_ICON == "paw":
        return paw_icon(side, color)
    if STEPS_ICON != "footprint":
        raise ConfigError(f"STEPS_ICON: unknown icon '{STEPS_ICON}' (use 'footprint' or 'paw')")
    return footprint_icon(side, color)


def layout_data(digits: dict, icon: Image.Image, center: tuple[int, int], max_digits: int,
                folder: str, spacing: int = 5) -> dict:
    """
    Icon + number (TEXT_IMG left-aligned in a box of max_digits).
    The group is centred on 'center' when the number has all its digits.
    """
    wc, h = digits["0"].width, digits["0"].height
    wide = max_digits * wc
    total = icon.width + spacing + wide
    x = round(center[0] - total / 2)
    return {
        "iconX": x, "iconY": round(center[1] - icon.height / 2),
        "iconW": icon.width, "iconH": icon.height,
        "x": x + icon.width + spacing, "y": round(center[1] - h / 2), "w": wide, "h": h,
        "folder": folder,
    }


# weather: values shown in the previews (WEATHER_NAMES icon code, temperature in degrees)
WEATHER_SAMPLE = dict(icon=6, temperature=-2)


def temperature_series(style: str) -> dict[str, Image.Image]:
    """
    Digits 0-9 (tabular) + 'minus' (negative_image), 'degree' (unit °, also for °F)
    and 'empty' (--, invalid_image). Minus and degree share the digits' baseline.
    """
    st = STYLES[style]
    digits = glyphs([str(i) for i in range(10)], st)
    h = next(iter(digits.values())).height
    signs = glyphs([str(i) for i in range(10)] + ["-", "°"], st, tabular=False, height=h)
    digits["minus"] = signs["-"]
    digits["degree"] = signs["°"]
    digits["empty"] = glyphs(["--"], st, tabular=False, height=h)["--"]
    return digits


def layout_temperature(digits: dict, center: tuple[int, int], folder: str) -> dict:
    """TEXT_IMG box centred on 'center', wide enough for '-000°'; the text is centred (CENTER_H)."""
    wc, h = digits["0"].width, digits["0"].height
    wide = digits["minus"].width + 3 * wc + digits["degree"].width
    return {"x": round(center[0] - wide / 2), "y": round(center[1] - h / 2), "w": wide, "h": h,
            "folder": folder}


def layout_weather(side: int, center: tuple[int, int]) -> dict:
    return {"x": round(center[0] - side / 2), "y": round(center[1] - side / 2), "w": side, "h": side}


def layout_date(data: dict, center: tuple[int, int], spacing: int = 0) -> dict:
    ws = next(iter(data["week"]["en"].values())).width
    wc, h = data["digits"]["0"].width, data["digits"]["0"].height
    total = ws + spacing + 2 * wc
    x = round(center[0] - total / 2)
    y = round(center[1] - h / 2)
    return {"weekX": x, "weekY": y, "dayX": x + ws + spacing, "dayY": y}


# =========================================================================== variants
# veil = soft shape painted into the background under the text (center, radii, colour, opacity)
DARK_VEIL = dict(color=(4, 8, 30), alpha=0.55, blur=14)
LIGHT_VEIL = dict(color=(255, 255, 255), alpha=0.72, blur=10)

# A variant (in the config's VARIANTS) is a dict with these keys, all optional except title;
# centres are (x, y) in px on the W x W design (full list: references/generator.md):
#   title="..."                       caption of the previews
#   time=(style, center)              digital HH:MM (IMG_TIME)
#   seconds=style                     seconds after the minutes, same IMG_TIME (only with time=)
#   date=(style, center)              weekday + day of month (IMG_WEEK + IMG_DATE)
#   heart=(style, center)             heart + bpm (IMG + TEXT_IMG HEART)
#   steps=(style, center)             footprint/paw + steps (IMG + TEXT_IMG STEP)
#   weather=(side, center)            current weather icon, 29 images (IMG_LEVEL WEATHER_CURRENT)
#   temperature=(style, center)       current temperature with minus and ° (TEXT_IMG WEATHER_CURRENT)
#   veils=[dict(DARK_VEIL, center=, radii=(rx, ry)), ...]   contrast under the text
#   hands=True                        hour/minute/second hands + hour marks (TIME_POINTER)
#   aod_time / aod_date / aod_decoration   the same elements for the Always-On Display
#   snowfall / flame / twinkle_lights / window_glow / zzz   animations (IMG_ANIM)

# length, tail, width (px) of the hands; None = proportional to W (a config may set them)
HAND_SIZES = None
SECOND_HAND = None


class ConfigError(Exception):
    """A problem in the watch face config, reported without a traceback."""


def build(name: str) -> dict:
    """Create in memory every image and the layout of one variant."""
    v = VARIANTS[name]
    bg = with_veils(background(), v.get("veils", []))
    out = {"bg": bg, "img": {"root": {}}, "layout": {}}
    if "time" in v:
        style, center = v["time"]
        digits = time_series(style)
        out["img"]["time"] = digits
        sec = None
        if "seconds" in v:
            sec = glyphs([str(i) for i in range(10)], STYLES[v["seconds"]])
            out["img"]["sec"] = sec
        out["layout"]["time"] = layout_time(digits, center, sec,
                                            STYLES[v["seconds"]].get("spacing", 4) if sec else 0)
    for key, info in HEALTH.items():
        if key in v:
            style, center = v[key]
            folder = "num_" + style
            digits = data_series(style)
            out["img"][folder] = digits
            side = STYLES[style].get("icon", round(digits["0"].height * 0.8))
            icon = data_icon(key, style, side)
            out["img"]["root"]["ic_" + key] = icon
            out["layout"][key] = layout_data(digits, icon, center, info["digits"], folder,
                                             STYLES[style].get("spacing", 5))
    if "weather" in v:
        side, center = v["weather"]
        out["img"]["weather"] = {str(i): weather_icon(i, side) for i in range(len(WEATHER_NAMES))}
        out["layout"]["weather"] = layout_weather(side, center)
    if "temperature" in v:
        style, center = v["temperature"]
        folder = "temp_" + style
        digits = temperature_series(style)
        out["img"][folder] = digits
        out["layout"]["temperature"] = layout_temperature(digits, center, folder)
    if "flame" in v:
        cfg = v["flame"]
        frames, (x, y, w, h) = flame_frames(bg, cfg)
        out["img"]["flame"] = {f"flame_{i}": im for i, im in enumerate(frames)}
        out["layout"]["flame"] = {"x": x, "y": y, "w": w, "h": h, "path": "images/flame",
                                  "prefix": "flame", "size": len(frames), "fps": cfg.get("fps", 12)}
    exclude = [veil["box"] for veil in v.get("veils", []) if "box" in veil]
    if "snowfall" in v:
        cfg = v["snowfall"]
        frames = snowfall_frames(cfg, exclude)
        out["img"]["snow"] = {f"snow_{i}": im for i, im in enumerate(frames)}
        out["layout"]["snow"] = {"x": 0, "y": 0, "w": W, "h": W, "path": "images/snow",
                                 "prefix": "snow", "size": len(frames), "fps": cfg.get("fps", 12)}
    # overlay animations: one IMG_ANIM each, in the order of the LAYOUT.animations list
    animations = []
    for key, make in (("twinkle_lights", twinkle_lights_frames), ("window_glow", window_glow_frames),
                      ("zzz", zzz_frames)):
        if key not in v:
            continue
        cfg = v[key]
        if key == "zzz":
            frames, (x, y, w, h) = make(cfg, exclude)
        else:
            res = make(bg, cfg, exclude)
            frames, (x, y, w, h) = res[0], res[1]
            if key == "twinkle_lights":
                out.setdefault("info", {})["twinkle_lights"] = res[2]
        out["img"][key] = {f"{key}_{i}": im for i, im in enumerate(frames)}
        animations.append({"x": x, "y": y, "w": w, "h": h, "path": f"images/{key}", "prefix": key,
                           "size": len(frames), "fps": cfg.get("fps", 8)})
    if animations:
        out["layout"]["animations"] = animations
    if "aod_time" in v:
        style, center = v["aod_time"]
        digits = time_series(style)
        out["img"]["time_aod"] = digits
        out["layout"]["aodTime"] = layout_time(digits, center)
    for key, suffix, lay in (("date", "", "date"), ("aod_date", "_aod", "aodDate")):
        if key in v:
            style, center = v[key]
            d = date_series(style)
            out["img"]["date" + suffix] = d["digits"]
            for lang, g in d["week"].items():
                out["img"][f"week_{lang}{suffix}"] = {str(i + 1): g[n] for i, n in enumerate(WEEKDAYS[lang])}
            out["layout"][lay] = layout_date(d, center, STYLES[style].get("spacing", 0))
    if "aod_decoration" in v:
        cfg = v["aod_decoration"]
        deco = aod_decoration(cfg.get("shape", "star"), tuple(cfg.get("color", (255, 214, 120, 255))))
        out["img"]["root"]["aod_decoration"] = deco
        cx, cy = cfg["center"]
        out["layout"]["aodDecoration"] = [cx - deco.width // 2, cy - deco.height // 2]
    if v.get("hands"):
        sizes = HAND_SIZES or dict(hour=(round(W * 0.253), 22, 16.0), minute=(round(W * 0.382), 26, 12.0))
        hours, minutes = hand(*sizes["hour"]), hand(*sizes["minute"])
        seconds = second_hand(*(SECOND_HAND or (round(W * 0.42), 44)))
        out["img"]["hands"] = {"hour": hours[0], "minute": minutes[0], "second": seconds[0], "cap": hub_cap()}
        out["layout"]["hands"] = {
            "cx": CX, "cy": CY,
            "hour": [hours[1], hours[2]], "minute": [minutes[1], minutes[2]], "second": [seconds[1], seconds[2]],
            "cap": [CX - 15, CY - 15],
        }
        hours_a = hand(*sizes["hour"], aod=True)
        minutes_a = hand(*sizes["minute"], aod=True)
        out["img"]["hands_aod"] = {"hour": hours_a[0], "minute": minutes_a[0], "cap": hub_cap(aod=True)}
        out["layout"]["aodHands"] = {
            "cx": CX, "cy": CY, "hour": [hours_a[1], hours_a[2]], "minute": [minutes_a[1], minutes_a[2]],
            "cap": [CX - 15, CY - 15],
        }
        out["bg"] = Image.alpha_composite(bg.convert("RGBA"), hour_marks(GOLD, BROWN)).convert("RGB")
        out["img"]["root"]["aod_indices"] = hour_marks((200, 200, 200, 255), None, 2.5, 4.0, 0)
        out["layout"]["aodIndices"] = True
    return out


# =========================================================================== simulation (previews)
def paste(canvas: Image.Image, im: Image.Image, x: int, y: int):
    canvas.alpha_composite(im, (x, y))


def draw_time(canvas, digits, lay, hh, mm):
    x = lay["x"]
    for ch in f"{hh:02d}":
        paste(canvas, digits[ch], x, lay["y"]); x += digits[ch].width
    paste(canvas, digits["colon"], x, lay["y"])
    x = lay["minuteX"]
    for ch in f"{mm:02d}":
        paste(canvas, digits[ch], x, lay["y"]); x += digits[ch].width


def draw_seconds(canvas, digits, lay, ss):
    x = lay["secondX"]
    for ch in f"{ss:02d}":
        paste(canvas, digits[ch], x, lay["secondY"]); x += digits[ch].width


def draw_data(canvas, img, key, lay, value):
    """Left-aligned TEXT_IMG: digits start at x, no leading zeros."""
    paste(canvas, img["root"]["ic_" + key], lay["iconX"], lay["iconY"])
    x = lay["x"]
    for ch in str(value):
        c = img[lay["folder"]][ch]
        paste(canvas, c, x, lay["y"]); x += c.width


def draw_temperature(canvas, img, lay, degrees):
    """Centred TEXT_IMG (CENTER_H): [minus] digits degree."""
    c = img[lay["folder"]]
    parts = ([c["minus"]] if degrees < 0 else []) + [c[ch] for ch in str(abs(degrees))] + [c["degree"]]
    x = lay["x"] + (lay["w"] - sum(p.width for p in parts)) // 2
    for p in parts:
        paste(canvas, p, x, lay["y"]); x += p.width


def draw_date(canvas, img, suffix, lay, weekday, day, lang="en"):
    paste(canvas, img[f"week_{lang}{suffix}"][str(weekday)], lay["weekX"], lay["weekY"])
    x = lay["dayX"]
    for ch in f"{day:02d}":
        c = img["date" + suffix][ch]
        paste(canvas, c, x, lay["dayY"]); x += c.width


def rotate(canvas, im, pos, angle, cx=None, cy=None):
    cx = CX if cx is None else cx
    cy = CY if cy is None else cy
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    layer.alpha_composite(im, (cx - pos[0], cy - pos[1]))
    layer = layer.rotate(-angle, resample=Image.BICUBIC, center=(cx + 0.5, cy + 0.5))
    canvas.alpha_composite(layer)


def animations_of(lay: dict) -> list[dict]:
    """Every IMG_ANIM of the layout, in the creation order of index.js."""
    return [lay[k] for k in ("flame", "snow") if k in lay] + lay.get("animations", [])


def render(data: dict, aod: bool, time=(10, 9, 36), date=None, lang="en", frame=0,
           seconds: float | None = None) -> Image.Image:
    """Simulated screen. Animations: 'seconds' elapsed (each IMG_ANIM at its fps) or 'frame'."""
    date = date or dt.date.today()
    hh, mm, ss = time
    lay, img = data["layout"], data["img"]
    canvas = Image.new("RGBA", (W, W), (0, 0, 0, 255))
    if not aod:
        canvas.alpha_composite(data["bg"].convert("RGBA"))
        for a in animations_of(lay):                # same order as the widgets in index.js
            k = frame if seconds is None else int(seconds * a["fps"] + 1e-6)
            im = img[a["path"].split("/")[-1]][f"{a['prefix']}_{k % a['size']}"]
            canvas.alpha_composite(im.convert("RGBA"), (a["x"], a["y"]))
        if "time" in lay:
            draw_time(canvas, img["time"], lay["time"], hh, mm)
            if "secondX" in lay["time"]:
                draw_seconds(canvas, img["sec"], lay["time"], ss)
        if "date" in lay:
            draw_date(canvas, img, "", lay["date"], date.isoweekday(), date.day, lang)
        for key, info in HEALTH.items():
            if key in lay:
                draw_data(canvas, img, key, lay[key], info["sample"])
        if "weather" in lay:
            paste(canvas, img["weather"][str(WEATHER_SAMPLE["icon"])], lay["weather"]["x"], lay["weather"]["y"])
        if "temperature" in lay:
            draw_temperature(canvas, img, lay["temperature"], WEATHER_SAMPLE["temperature"])
        if "hands" in lay:
            l, h = lay["hands"], img["hands"]
            rotate(canvas, h["hour"], l["hour"], (hh % 12 + mm / 60) * 30)
            rotate(canvas, h["minute"], l["minute"], (mm + ss / 60) * 6)
            rotate(canvas, h["second"], l["second"], ss * 6)
            paste(canvas, h["cap"], *l["cap"])
    else:
        if "aodIndices" in lay:
            canvas.alpha_composite(img["root"]["aod_indices"])
        if "aodDecoration" in lay:
            paste(canvas, img["root"]["aod_decoration"], *lay["aodDecoration"])
        if "aodTime" in lay:
            draw_time(canvas, img["time_aod"], lay["aodTime"], hh, mm)
        if "aodDate" in lay:
            draw_date(canvas, img, "_aod", lay["aodDate"], date.isoweekday(), date.day, lang)
        if "aodHands" in lay:
            l, h = lay["aodHands"], img["hands_aod"]
            rotate(canvas, h["hour"], l["hour"], (hh % 12 + mm / 60) * 30)
            rotate(canvas, h["minute"], l["minute"], mm * 6)
            paste(canvas, h["cap"], *l["cap"])
    black = Image.new("RGBA", (W, W), (0, 0, 0, 255))
    return Image.composite(canvas, black, round_mask(W)).convert("RGB")


def round_preview(screen: Image.Image, side: int):
    """preview_<side>x<side>.png: active screen of the applied variant, round with transparent corners."""
    im = screen.resize((side, side), Image.LANCZOS).convert("RGBA")
    im.putalpha(round_mask(side))
    im.save(PREVIEW_DIR / f"preview_{side}x{side}.png", optimize=True)


def aod_lit_ratio(im: Image.Image) -> float:
    """Percentage of lit pixels inside the circle (Zepp AOD rule: <= 10%)."""
    m = round_mask(W).point(lambda v: 255 if v > 127 else 0)
    lit = im.convert("L").point(lambda v: 255 if v > 10 else 0)
    tot = m.histogram()[255]
    on = Image.composite(lit, Image.new("L", im.size, 0), m).histogram()[255]
    return 100 * on / tot


def watch_mockup(screen: Image.Image, caption: str, below: str = "") -> Image.Image:
    """Simple mockup: round display with a dark bezel and a caption."""
    margin, bezel = 40, 22
    side = W + 2 * (margin + bezel)
    canvas = Image.new("RGB", (side * SS, (side + 70) * SS), (24, 26, 32))
    d = ImageDraw.Draw(canvas)
    c = side * SS / 2
    for r, col in ((W / 2 + bezel, (58, 60, 66)), (W / 2 + bezel - 4, (16, 16, 18)), (W / 2 + 3, (0, 0, 0))):
        d.ellipse((c - r * SS, c - r * SS, c + r * SS, c + r * SS), fill=col)
    canvas = downscale(canvas)
    canvas.paste(screen, (margin + bezel, margin + bezel), round_mask(W))
    d = ImageDraw.Draw(canvas)
    d.text((side / 2, side + 8), caption, font=font(fonts.CAPTION_FONT_BOLD, 22), anchor="mm", fill=(235, 235, 235))
    if below:
        d.text((side / 2, side + 38), below, font=font(fonts.CAPTION_FONT, 18), anchor="mm", fill=(160, 165, 175))
    return canvas


def real_size_sheet(real: list):
    """
    Every variant at the watch's physical size when opened at 100% zoom on a 96 dpi screen
    (Windows at 100% scaling): to judge readability as on the wrist.
    """
    side = round(DIAMETER_MM / 25.4 * 96)
    cell, text = side + 40, 22
    sheet = Image.new("RGB", (cell * len(real), 2 * (cell + text) + 30), (24, 26, 32))
    d = ImageDraw.Draw(sheet)
    d.text((8, 6), f"Real size ({DIAMETER_MM} mm = {side} px at 96 dpi): open at 100% zoom",
           font=font(fonts.CAPTION_FONT, 14), fill=(170, 175, 185))
    mask = round_mask(side)
    for i, (name, normal, aod) in enumerate(real):
        for r, im in enumerate((normal, aod)):
            x, y = i * cell + 20, 30 + r * (cell + text)
            sheet.paste(im.resize((side, side), Image.LANCZOS), (x, y), mask)
            d.text((x + side / 2, y + side + 12), name + (" AOD" if r else ""),
                   font=font(fonts.CAPTION_FONT_BOLD, 13), anchor="mm", fill=(220, 220, 225))
    sheet.save(PREVIEW_DIR / "real_size.png")


def animation_gif(data: dict, name: str, today):
    """
    <variant>_animation.gif: active screen with every animation, each at its own fps.
    Length = least common multiple of the cycles (frames / fps), sampled at the highest fps.
    """
    anim = animations_of(data["layout"])
    if not anim:
        return
    cycles = [Fraction(a["size"], a["fps"]) for a in anim]
    length = Fraction(math.lcm(*[c.numerator for c in cycles]), math.gcd(*[c.denominator for c in cycles]))
    fps = max(a["fps"] for a in anim)
    n = math.ceil(length * fps)
    frames = [render(data, aod=False, date=today, seconds=f / fps) for f in range(n)]
    save_gif(frames, PREVIEW_DIR / f"{name}_animation.gif", round(1000 / fps))


def save_gif(frames: list[Image.Image], path: Path, duration_ms: int):
    """
    Light GIF: one palette shared by all frames (no dithering, so still pixels stay identical)
    and, from the second frame on, pixels equal to the previous frame become transparent
    (disposal 1: the previous frame stays). Only what moves changes.
    """
    sample = Image.new("RGB", (W, W * 3))
    for i, k in enumerate((0, len(frames) // 3, 2 * len(frames) // 3)):
        sample.paste(frames[k], (0, i * W))
    pal = sample.quantize(colors=255, dither=Image.Dither.NONE)      # indices 0..254, 255 = transparent
    indices = [np.asarray(f.quantize(palette=pal, dither=Image.Dither.NONE)) for f in frames]
    out = []
    for i, a in enumerate(indices):
        b = a.copy()
        if i:
            b[a == indices[i - 1]] = 255
        im = Image.fromarray(b, "P")
        im.putpalette(pal.getpalette()[:765] + [0, 0, 0])
        out.append(im)
    out[0].save(path, save_all=True, append_images=out[1:], duration=duration_ms, loop=0,
                transparency=255, disposal=1, optimize=False)


def weather_sheet(side: int = 96):
    """weather_icons.png: the 29 weather icons enlarged on a dark background, with code and name."""
    if not any("weather" in v for v in VARIANTS.values()):
        return
    cols, cell_w, cell_h = 6, 190, side + 44
    rows = math.ceil(len(WEATHER_NAMES) / cols)
    sheet = Image.new("RGBA", (cols * cell_w, rows * cell_h), (16, 20, 40, 255))
    d = ImageDraw.Draw(sheet)
    f = font(fonts.CAPTION_FONT, 18)
    for i, name in enumerate(WEATHER_NAMES):
        x, y = (i % cols) * cell_w, (i // cols) * cell_h
        sheet.alpha_composite(weather_icon(i, side), (x + (cell_w - side) // 2, y + 6))
        d.text((x + cell_w // 2, y + side + 24), f"{i} {name}", font=f, anchor="mm", fill=(230, 230, 230))
    sheet.convert("RGB").save(PREVIEW_DIR / "weather_icons.png")


# =========================================================================== writing files
def save_assets(data: dict):
    if IMG_DIR.exists():
        shutil.rmtree(IMG_DIR)
    IMG_DIR.mkdir(parents=True)
    data["bg"].save(IMG_DIR / "bg.png", optimize=True)
    for folder, imgs in data["img"].items():
        dest = IMG_DIR if folder == "root" else IMG_DIR / folder
        dest.mkdir(exist_ok=True)
        for name, im in imgs.items():
            im.save(dest / f"{name}.png", optimize=True)
    # preview for the watch face picker / store: round, transparent corners
    preview = render(data, aod=False).resize((PREVIEW_SIZE, PREVIEW_SIZE), Image.LANCZOS).convert("RGBA")
    preview.putalpha(round_mask(PREVIEW_SIZE))
    preview.save(IMG_DIR / "preview.png", optimize=True)


def js(value, indent=2) -> str:
    """Serialize the layout as a readable JavaScript object."""
    sp = " " * indent
    if isinstance(value, dict):
        rows = [f"{sp}{k}: {js(v, indent + 2).lstrip()}," for k, v in value.items()]
        return "{\n" + "\n".join(rows) + "\n" + " " * (indent - 2) + "}"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str):
        return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"
    if isinstance(value, (list, tuple)):
        if any(isinstance(v, dict) for v in value):     # list of objects: one per line
            rows = [f"{sp}{js(v, indent + 2)}," for v in value]
            return "[\n" + "\n".join(rows) + "\n" + " " * (indent - 2) + "]"
        return "[" + ", ".join(js(v) for v in value) + "]"
    return str(value)


def save_layout(name: str, data: dict):
    text = (
        "// Generated by watchface_generator.py: do not edit by hand.\n"
        f"// Coordinates in px on the {W} x {W} design ({DEVICE}).\n"
        f"export const VARIANT = '{name}'\n\n"
        f"export const LAYOUT = {js(data['layout'])}\n\n"
        f"export const SCREEN = {W}\n"
    )
    path = PROJECT / "watchface" / "layout.js"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


# =========================================================================== configuration
VARIANT_KEYS = {"title", "time", "seconds", "date", "heart", "steps", "weather", "temperature", "veils",
                "hands", "aod_time", "aod_date", "aod_decoration", "snowfall", "flame", "twinkle_lights",
                "window_glow", "zzz"}
STYLE_KEYS = ("time", "date", "heart", "steps", "temperature", "aod_time", "aod_date")   # (style, center)


def check_variants(config_name: str):
    """Fail early, with a readable message, on unknown variant keys and missing style names."""
    for name, v in VARIANTS.items():
        unknown = sorted(set(v) - VARIANT_KEYS)
        if unknown:
            raise ConfigError(f"{config_name}: variant '{name}' has unknown keys {', '.join(unknown)}; "
                              f"known keys: {', '.join(sorted(VARIANT_KEYS))}")
        used = [v[k][0] for k in STYLE_KEYS if k in v] + ([v["seconds"]] if "seconds" in v else [])
        for style in used:
            if style not in STYLES:
                raise ConfigError(f"{config_name}: variant '{name}' uses style '{style}', which is not in STYLES "
                                  f"({', '.join(STYLES)})")


def load_config(path: Path):
    """
    Execute the config file inside this module: the variables it defines (and any function it
    redefines, e.g. background) replace the defaults. Then resolve paths (relative to the
    config file) and the screen centre.
    """
    global CX, CY, IMAGE, PROJECT, IMG_DIR, PREVIEW_DIR, CONFIG_DIR
    path = Path(path).resolve()
    if not path.is_file():
        raise ConfigError(f"config not found: {path}")
    CONFIG_DIR = path.parent
    fonts.base_dir = CONFIG_DIR
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), globals())
    missing = [k for k in REQUIRED if k not in globals()]
    if missing:
        raise ConfigError(f"{path.name}: missing {', '.join(missing)}")
    if DEFAULT_VARIANT not in VARIANTS:
        raise ConfigError(f"{path.name}: DEFAULT_VARIANT '{DEFAULT_VARIANT}' is not in VARIANTS")
    check_variants(path.name)
    CX = CY = W // 2
    IMAGE = CONFIG_DIR / IMAGE
    if not IMAGE.is_file():
        raise ConfigError(f"{path.name}: IMAGE not found: {IMAGE}")
    PROJECT = CONFIG_DIR / PROJECT
    IMG_DIR = PROJECT / "assets" / f"{TARGET}.r" / "images"
    PREVIEW_DIR = CONFIG_DIR / (PREVIEWS or Path("previews") / PROJECT.name)


# =========================================================================== main
def run(argv=None):
    pre = argparse.ArgumentParser(add_help=False)
    pre.add_argument("--config", required=True, help="watch face config file (.py)")
    known, _ = pre.parse_known_args(argv)
    load_config(Path(known.config))

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                 parents=[pre])
    ap.add_argument("--variant", choices=VARIANTS, default=DEFAULT_VARIANT)
    ap.add_argument("--previews-only", action="store_true", help="do not touch the Zeus project")
    args = ap.parse_args(argv)

    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    background().save(PREVIEW_DIR / f"background_{W}x{W}.png", optimize=True)

    today = dt.date.today()
    cards = []
    real = []
    for name, v in VARIANTS.items():
        data = build(name)
        normal = render(data, aod=False, date=today)
        aod = render(data, aod=True, date=today)
        normal.save(PREVIEW_DIR / f"{name}_normal.png")
        animation_gif(data, name, today)
        aod.save(PREVIEW_DIR / f"{name}_aod.png")
        lit = aod_lit_ratio(aod)
        print(f"{name:10s} AOD lit pixels: {lit:4.1f}%  layout keys: {', '.join(data['layout'])}")
        if "twinkle_lights" in data.get("info", {}):
            print(f"{'':10s} twinkle lights found: {data['info']['twinkle_lights']}")
        real.append((name, normal, aod))
        if name == args.variant:
            round_preview(normal, LARGE_PREVIEW_SIZE)
        cards.append((watch_mockup(normal, v.get("title", name), "active screen"),
                      watch_mockup(aod, f"{name} - Always-On", f"lit pixels {lit:.1f}% (Zepp limit 10%)")))
        if name == args.variant and not args.previews_only:
            save_assets(data)
            save_layout(name, data)

    # comparison grids (max 3 columns): active screen and Always-On separately,
    # so the cards stay large and readable even with many variants
    sw, sh = cards[0][0].size
    cols = min(3, len(cards))
    rows = math.ceil(len(cards) / cols)
    for index, file_name in ((0, "variants.png"), (1, "aod.png")):
        sheet = Image.new("RGB", (sw * cols, sh * rows), (24, 26, 32))
        for i, card in enumerate(cards):
            sheet.paste(card[index], ((i % cols) * sw, (i // cols) * sh))
        sheet.save(PREVIEW_DIR / file_name)
    real_size_sheet(real)
    weather_sheet()
    print("Previews in", PREVIEW_DIR)
    if not args.previews_only:
        print("Project updated with variant:", args.variant)


def main(argv=None):
    try:
        run(argv)
    except (ConfigError, FontNotFoundError) as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
