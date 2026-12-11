#!/usr/bin/env python3
"""
Check sheet of an animation: the same area of the watch face, enlarged, at several moments.
Lets you judge blinking, flickering and paths without playing the GIF (useful for assistants
that can only view still images).

    python frame_sheet.py --config watchfaces/my_face.py --variant animated \
        --box 180,230,340,370 --zoom 3 --times 0,0.5,1,1.5,2,2.5 --out /tmp/zzz.png

--box x0,y0,x1,y1 on the W x W design; --times in seconds (each IMG_ANIM at its own fps, as
on the watch). Touches neither the project nor the previews.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "generator"))

import watchface_generator as gen  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True)
    ap.add_argument("--variant")
    ap.add_argument("--box", required=True, help="x0,y0,x1,y1")
    ap.add_argument("--zoom", type=int, default=3)
    ap.add_argument("--times", default="0,0.33,0.67,1,1.33,1.67", help="seconds, comma separated")
    ap.add_argument("--columns", type=int, default=3)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    try:
        gen.load_config(Path(a.config))
        data = gen.build(a.variant or gen.DEFAULT_VARIANT)
    except (gen.ConfigError, gen.FontNotFoundError) as e:
        sys.exit(f"error: {e}")
    box = tuple(int(v) for v in a.box.split(","))
    frames = []
    for t in (float(v) for v in a.times.split(",")):
        f = gen.render(data, aod=False, seconds=t).crop(box)
        f = f.resize((f.width * a.zoom, f.height * a.zoom), Image.NEAREST)
        ImageDraw.Draw(f).text((4, 4), f"t={t:.2f}s", fill=(0, 255, 255))
        frames.append(f)
    w, h = frames[0].size
    cols = min(a.columns, len(frames))
    rows = (len(frames) + cols - 1) // cols
    sheet = Image.new("RGB", (w * cols + 4 * (cols - 1), h * rows + 4 * (rows - 1)), (255, 0, 255))
    for i, f in enumerate(frames):
        sheet.paste(f, ((i % cols) * (w + 4), (i // cols) * (h + 4)))
    sheet.save(a.out)
    for anim in gen.animations_of(data["layout"]):
        print(f"{anim['prefix']:15s} box {anim['x']},{anim['y']} {anim['w']}x{anim['h']}  "
              f"{anim['size']} frames at {anim['fps']} fps")
    print("Sheet:", a.out)


if __name__ == "__main__":
    main()
