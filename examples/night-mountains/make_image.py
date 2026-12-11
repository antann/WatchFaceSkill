#!/usr/bin/env python3
"""
Draw the source illustration of the example watch face: a snowy mountain night with a small
cabin (two lit windows and a chimney), a lantern and a pine tree with warm lights.

Everything is drawn with Pillow from code (fixed random seed), so the image is free to use
and identical on every machine.

    python make_image.py            # writes source.png (1000 x 1000) next to this file
"""
from __future__ import annotations

import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SIZE = 1000
SS = 2                              # supersampling
OUT = Path(__file__).resolve().parent / "source.png"


def lerp(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def sky(n: int) -> Image.Image:
    """Vertical gradient: deep night blue at the top, lighter teal-blue at the horizon."""
    top, mid, low = np.array([8, 12, 38]), np.array([22, 38, 86]), np.array([58, 92, 140])
    t = np.linspace(0, 1, n)[:, None]
    col = np.where(t < 0.55, top + (mid - top) * (t / 0.55), mid + (low - mid) * ((t - 0.55) / 0.45))
    arr = np.repeat(col[:, None, :], n, axis=1)
    return Image.fromarray(arr.astype("uint8"), "RGB")


def ridge(rnd: random.Random, n: int, base: float, height: float, peaks: int) -> list[tuple[float, float]]:
    """Mountain silhouette: sum of a few random sines plus sharp peaks."""
    phases = [rnd.uniform(0, 2 * math.pi) for _ in range(4)]
    centers = [rnd.uniform(0.05, 0.95) for _ in range(peaks)]
    pts = []
    for i in range(0, 201):
        x = i / 200
        y = base - height * (0.35 + 0.15 * math.sin(3 * x * math.pi + phases[0])
                             + 0.08 * math.sin(7 * x * math.pi + phases[1]))
        for c in centers:
            y -= height * 0.55 * max(0.0, 1 - abs(x - c) / 0.11)
        pts.append((x * n, y))
    return pts + [(n, n), (0, n)]


def main():
    n = SIZE * SS
    rnd = random.Random(2026)
    im = sky(n)
    d = ImageDraw.Draw(im)

    # stars
    for _ in range(260):
        x, y = rnd.uniform(0, n), rnd.uniform(0, n * 0.55)
        r = rnd.choice((1.0, 1.2, 1.6, 2.2)) * SS
        b = rnd.randint(150, 255)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(b, b, min(255, b + 20)))

    # moon with a soft glow
    mx, my, mr = 0.74 * n, 0.2 * n, 0.055 * n
    glow = Image.new("L", (n, n), 0)
    ImageDraw.Draw(glow).ellipse((mx - mr * 2.6, my - mr * 2.6, mx + mr * 2.6, my + mr * 2.6), fill=90)
    glow = glow.filter(ImageFilter.GaussianBlur(mr * 0.9))
    im = Image.composite(Image.new("RGB", (n, n), (150, 170, 210)), im, glow)
    d = ImageDraw.Draw(im)
    d.ellipse((mx - mr, my - mr, mx + mr, my + mr), fill=(246, 240, 214))
    d.ellipse((mx - mr * 0.45, my - mr * 0.25, mx - mr * 0.15, my + mr * 0.05), fill=(226, 220, 196))
    d.ellipse((mx + mr * 0.2, my + mr * 0.3, mx + mr * 0.5, my + mr * 0.6), fill=(230, 224, 200))

    # mountains: far (pale), middle, near (dark), each with snow caps
    for base, height, peaks, col, snow in ((0.62, 0.3, 3, (64, 84, 124), (196, 210, 232)),
                                           (0.70, 0.24, 4, (40, 56, 92), (176, 192, 220)),
                                           (0.77, 0.14, 3, (26, 38, 66), (150, 168, 200))):
        pts = ridge(rnd, n, base * n, height * n, peaks)
        d.polygon(pts, fill=col)
        cap = Image.new("L", (n, n), 0)
        ImageDraw.Draw(cap).polygon([(x, y + 0.035 * n) for x, y in pts[:-2]] + pts[-3::-1], fill=255)
        mask = Image.new("L", (n, n), 0)
        ImageDraw.Draw(mask).polygon(pts, fill=255)
        limit = Image.new("L", (n, n), 0)
        ImageDraw.Draw(limit).rectangle((0, 0, n, (base - height * 0.55) * n), fill=255)
        snowcap = Image.fromarray(np.minimum(np.asarray(mask), np.minimum(255 - np.asarray(cap), np.asarray(limit))))
        im.paste(snow, (0, 0), snowcap)
        d = ImageDraw.Draw(im)

    # snowy ground with soft drifts
    ground = [(0, 0.8 * n)] + [(x, 0.8 * n - 0.02 * n * math.sin(x / n * 5 + 1)) for x in range(0, n + 1, 20)] + [(n, n), (0, n)]
    d.polygon(ground, fill=(206, 218, 238))
    for _ in range(7):
        x, y = rnd.uniform(0, n), rnd.uniform(0.84, 0.97) * n
        w, h = rnd.uniform(0.12, 0.25) * n, rnd.uniform(0.015, 0.03) * n
        d.ellipse((x - w, y - h, x + w, y + h), fill=(226, 234, 248))

    # cabin
    u = n / 1000
    x0, x1, yb = 300 * u, 520 * u, 800 * u
    d.rectangle((x0, 640 * u, x1, yb), fill=(96, 58, 34))
    for k in range(7):                                         # log lines
        y = 652 * u + k * 22 * u
        d.line((x0, y, x1, y), fill=(70, 40, 22), width=round(3 * u))
    d.rectangle((488 * u, 540 * u, 508 * u, 610 * u), fill=(80, 50, 34))      # chimney
    d.rectangle((484 * u, 532 * u, 512 * u, 545 * u), fill=(230, 238, 250))
    d.polygon([(x0 - 30 * u, 650 * u), (410 * u, 560 * u), (x1 + 30 * u, 650 * u)], fill=(58, 34, 20))
    d.polygon([(x0 - 34 * u, 646 * u), (410 * u, 552 * u), (x1 + 34 * u, 646 * u),
               (x1 + 24 * u, 634 * u), (410 * u, 574 * u), (x0 - 24 * u, 634 * u)], fill=(236, 242, 252))
    for wx in (338, 448):                                      # two lit windows
        d.rectangle((wx * u, 680 * u, (wx + 40) * u, 724 * u), fill=(54, 32, 18))
        d.rectangle(((wx + 4) * u, 684 * u, (wx + 36) * u, 720 * u), fill=(255, 196, 92))
        d.line(((wx + 20) * u, 684 * u, (wx + 20) * u, 720 * u), fill=(120, 70, 30), width=round(3 * u))
        d.line(((wx + 4) * u, 702 * u, (wx + 36) * u, 702 * u), fill=(120, 70, 30), width=round(3 * u))
    d.rectangle((396 * u, 712 * u, 426 * u, yb), fill=(62, 36, 20))           # door
    d.ellipse((418 * u, 754 * u, 423 * u, 759 * u), fill=(232, 180, 80))

    # lantern on a post
    lx, ly = 600 * u, 690 * u
    d.rectangle((lx - 4 * u, ly, lx + 4 * u, 805 * u), fill=(40, 30, 26))
    d.rectangle((lx - 18 * u, ly - 40 * u, lx + 18 * u, ly + 2 * u), fill=(34, 26, 22))
    d.rectangle((lx - 13 * u, ly - 34 * u, lx + 13 * u, ly - 4 * u), fill=(255, 176, 70))
    d.ellipse((lx - 6 * u, ly - 28 * u, lx + 6 * u, ly - 8 * u), fill=(255, 238, 190))
    d.ellipse((lx - 3 * u, ly - 24 * u, lx + 3 * u, ly - 12 * u), fill=(255, 252, 240))
    d.polygon([(lx - 22 * u, ly - 40 * u), (lx, ly - 56 * u), (lx + 22 * u, ly - 40 * u)], fill=(34, 26, 22))

    # pine tree with warm lights
    tx, tb = 760 * u, 815 * u
    for k, (half, top) in enumerate(((92, 600), (74, 545), (56, 495), (38, 452))):
        y0 = tb - 30 * u - k * 58 * u
        d.polygon([(tx - half * u, y0), (tx, top * u), (tx + half * u, y0)], fill=(22, 70, 52))
        d.polygon([(tx - half * u, y0), (tx - half * 0.6 * u, y0 - 12 * u), (tx + half * 0.6 * u, y0 - 12 * u),
                   (tx + half * u, y0)], fill=(226, 236, 250))
    d.rectangle((tx - 9 * u, tb - 32 * u, tx + 9 * u, tb), fill=(70, 44, 28))
    for k, (half, y) in enumerate(((70, 760), (60, 715), (48, 668), (40, 625), (30, 585), (20, 545), (12, 505))):
        for j in range(-2, 3):
            if abs(j) * 0.42 * half > half - 6:
                continue
            x = tx + j * 0.42 * half * u + (5 * u if k % 2 else -5 * u)
            r = 4.2 * u
            d.ellipse((x - r, y * u - r, x + r, y * u + r), fill=(255, 204, 96))

    im = im.resize((SIZE, SIZE), Image.LANCZOS)
    im.save(OUT, optimize=True)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
