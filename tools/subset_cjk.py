#!/usr/bin/env python3
"""Build the tiny CJK weekday fonts bundled with the skill.

The generator draws Chinese text only for the weekday images (week_sc / week_tc), so the
bundled fonts keep just those glyphs: a few KB instead of ~15 MB each.

    python tools/subset_cjk.py <NotoSansSC[wght].ttf> <NotoSansTC[wght].ttf>

Sources: https://github.com/google/fonts/tree/main/ofl/notosanssc and .../notosanstc (OFL-1.1).
The subsets are renamed ("Zepp Weekday SC/TC") as the OFL asks for modified versions.
"""
from __future__ import annotations

import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

GLYPHS = "周週一二三四五六日"
OUT = Path(__file__).resolve().parent.parent / "skills" / "zepp-watchface" / "fonts"


def build(src: Path, lang: str) -> Path:
    font = TTFont(src)
    if "fvar" in font:
        font = instancer.instantiateVariableFont(font, {"wght": 700})
    opts = subset.Options()
    opts.name_IDs = ["*"]
    opts.layout_features = []
    sub = subset.Subsetter(opts)
    sub.populate(text=GLYPHS)
    sub.subset(font)
    family = f"Zepp Weekday {lang.upper()}"
    for rec in font["name"].names:
        if rec.nameID in (1, 16):
            rec.string = family
        elif rec.nameID in (4,):
            rec.string = f"{family} Bold"
        elif rec.nameID in (6,):
            rec.string = f"ZeppWeekday{lang.upper()}-Bold"
    out = OUT / f"ZeppWeekday{lang.upper()}-Bold.ttf"
    font.save(out)
    return out


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    for path, lang in zip(sys.argv[1:], ("sc", "tc")):
        print(build(Path(path), lang))
