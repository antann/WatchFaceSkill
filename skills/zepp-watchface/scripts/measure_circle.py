#!/usr/bin/env python3
"""
Find the usable circle of a source image for a round watch face.

- Illustration that is already round on a plain background (black, white, transparent):
  finds the edge of the drawing along 720 rays, fits a least-squares circle and returns a
  radius slightly inside it, so no crescent of background is left in the crop.
- Full photo (content touches the edges): central square crop.

Usage:
    python measure_circle.py IMAGE [--check out.png]

Prints the IMAGE_CENTER / IMAGE_RADIUS lines to copy into the watch face config.
--check saves a reduced copy with the circle drawn in red: look at it.
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path

from PIL import Image, ImageDraw


def _background(px, w: int, h: int) -> tuple[int, int, int]:
    """Background colour: median of the pixels in the four corners (8 x 8 blocks)."""
    samples = []
    for x0, y0 in ((0, 0), (w - 8, 0), (0, h - 8), (w - 8, h - 8)):
        samples += [px[x, y][:3] for x in range(x0, x0 + 8) for y in range(y0, y0 + 8)]
    return tuple(sorted(c[i] for c in samples)[len(samples) // 2] for i in range(3))


def _fit_circle(points: list[tuple[float, float]]) -> tuple[float, float, float]:
    """Least-squares circle (Kasa method): x^2 + y^2 + a x + b y + c = 0."""
    n = len(points)
    sx = sum(p[0] for p in points); sy = sum(p[1] for p in points)
    sxx = sum(p[0] ** 2 for p in points); syy = sum(p[1] ** 2 for p in points)
    sxy = sum(p[0] * p[1] for p in points)
    sz = [p[0] ** 2 + p[1] ** 2 for p in points]
    bx = -sum(z * p[0] for z, p in zip(sz, points))
    by = -sum(z * p[1] for z, p in zip(sz, points))
    b1 = -sum(sz)
    # 3x3 system solved with Cramer's rule
    m = [[sxx, sxy, sx], [sxy, syy, sy], [sx, sy, n]]
    v = [bx, by, b1]

    def det(a):
        return (a[0][0] * (a[1][1] * a[2][2] - a[1][2] * a[2][1])
                - a[0][1] * (a[1][0] * a[2][2] - a[1][2] * a[2][0])
                + a[0][2] * (a[1][0] * a[2][1] - a[1][1] * a[2][0]))

    d = det(m)
    sol = []
    for col in range(3):
        mc = [row[:] for row in m]
        for r in range(3):
            mc[r][col] = v[r]
        sol.append(det(mc) / d)
    a, b, c = sol
    cx, cy = -a / 2, -b / 2
    return cx, cy, math.sqrt(cx * cx + cy * cy - c)


def measure(path: str | Path, threshold: int = 28, rays: int = 720, margin: int = 2) -> dict:
    im = Image.open(path)
    has_alpha = im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info)
    im = im.convert("RGBA")
    w, h = im.size
    px = im.load()
    bg = _background(px, w, h)

    def content(x: int, y: int) -> bool:
        r, g, b, a = px[x, y]
        if has_alpha:
            return a >= 128
        return max(abs(r - bg[0]), abs(g - bg[1]), abs(b - bg[2])) > threshold

    ox, oy = (w - 1) / 2, (h - 1) / 2
    edge, at_border = [], 0
    for i in range(rays):
        t = 2 * math.pi * i / rays
        dx, dy = math.cos(t), math.sin(t)
        # distance from the centre to the image border along this ray
        lim = min((ox / abs(dx)) if dx else math.inf, (oy / abs(dy)) if dy else math.inf)
        run, r = 0, lim
        while r > 0:
            x, y = int(round(ox + dx * r)), int(round(oy + dy * r))
            if content(x, y):
                run += 1
                if run == 3:                    # 3 pixels in a row: no JPEG noise
                    r += 2 * 0.5
                    break
            else:
                run = 0
            r -= 0.5
        if r >= lim - 1.5:
            at_border += 1
        else:
            edge.append((ox + dx * r, oy + dy * r))

    if at_border > rays * 0.5 or len(edge) < rays * 0.3:
        side = min(w, h)
        return dict(kind="full", center=(w // 2, h // 2), radius=side // 2, size=(w, h),
                    background=bg, note="content touches the edges: central square crop")

    points = edge
    for _ in range(2):                          # drop outliers and fit again
        cx, cy, r = _fit_circle(points)
        dev = [abs(math.hypot(x - cx, y - cy) - r) for x, y in points]
        mad = sorted(dev)[len(dev) // 2] or 1.0
        points = [p for p, s in zip(points, dev) if s <= 3 * mad + 1]
    cx, cy, r = _fit_circle(points)
    dists = sorted(math.hypot(x - cx, y - cy) for x, y in points)
    inner = dists[len(dists) // 100]            # 1st percentile: the innermost edge
    radius = int(min(inner, cx, cy, w - 1 - cx, h - 1 - cy)) - margin
    return dict(kind="round", center=(round(cx), round(cy)), radius=radius, size=(w, h),
                background=bg, fitted_radius=round(r, 1), points=len(points), rays_at_border=at_border)


def draw_check(path: str | Path, res: dict, out: str | Path, side: int = 700):
    im = Image.open(path).convert("RGB")
    k = side / max(im.size)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    (cx, cy), r = res["center"], res["radius"]
    d.ellipse(((cx - r) * k, (cy - r) * k, (cx + r) * k, (cy + r) * k), outline=(255, 0, 0), width=3)
    d.line(((cx - 8) * k, cy * k, (cx + 8) * k, cy * k), fill=(255, 0, 0), width=2)
    d.line((cx * k, (cy - 8) * k, cx * k, (cy + 8) * k), fill=(255, 0, 0), width=2)
    im.save(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("image")
    ap.add_argument("--check", help="PNG with the circle drawn on the image")
    ap.add_argument("--threshold", type=int, default=28, help="minimum difference from the background (0-255)")
    ap.add_argument("--margin", type=int, default=2, help="px taken off the radius for safety")
    a = ap.parse_args()
    res = measure(a.image, threshold=a.threshold, margin=a.margin)
    print(f"# {Path(a.image).name}: {res['size'][0]} x {res['size'][1]}, "
          f"{res['kind']} image, background {res['background']}")
    if res["kind"] == "full":
        print(f"# {res['note']}")
    else:
        print(f"# fitted radius {res['fitted_radius']}, points used {res['points']}, "
              f"rays touching the border {res['rays_at_border']}")
    print(f"IMAGE_CENTER = {tuple(res['center'])}")
    print(f"IMAGE_RADIUS = {res['radius']}")
    if a.check:
        draw_check(a.image, res, a.check)
        print(f"# check image saved to {a.check}")


if __name__ == "__main__":
    main()
