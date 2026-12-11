#!/usr/bin/env python3
"""Zip the skill folder for upload to chat assistants (one top-level folder, as they expect).

    python tools/package_skill.py [--out dist]      # -> dist/zepp-watchface.zip
"""
import argparse
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "zepp-watchface"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(ROOT / "dist"))
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    target = out / "zepp-watchface.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(SKILL.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc":
                z.write(p, Path("zepp-watchface") / p.relative_to(SKILL))
        # MIT: the licence must travel with every copy of the code
        z.write(ROOT / "LICENSE", "zepp-watchface/LICENSE")
    print(target, f"({target.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
