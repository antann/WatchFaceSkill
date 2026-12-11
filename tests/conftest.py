import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "zepp-watchface"
sys.path.insert(0, str(SKILL / "generator"))

import shutil
import subprocess

from PIL import Image, ImageDraw

GENERATOR = SKILL / "generator" / "watchface_generator.py"
FIXTURES = Path(__file__).resolve().parent / "fixtures"


def draw_source(path: Path, size=(600, 600), mode="RGB"):
    """Synthetic round illustration: dark sky disk with a lighter ground, on white."""
    im = Image.new("RGB", size, (255, 255, 255))
    d = ImageDraw.Draw(im)
    cx, cy = size[0] // 2, size[1] // 2
    r = min(size) // 2 - 20
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(20, 30, 70))
    d.chord((cx - r, cy - r, cx + r, cy + r), 20, 160, fill=(210, 220, 235))
    for i in range(12):
        d.ellipse((cx - 150 + i * 25, cy - 100, cx - 146 + i * 25, cy - 96), fill=(255, 200, 80))
    if mode == "RGBA":
        im = im.convert("RGBA")
        im.putalpha(200)
    elif mode == "P":
        im = im.convert("P")
    im.save(path)
    return path


def make_workspace(tmp_path: Path, name="mini", folder="ws", **image_kw) -> Path:
    """Copy a fixture config into tmp_path/folder and draw its source image. Returns the config path."""
    ws = tmp_path / folder
    ws.mkdir(parents=True, exist_ok=True)
    cfg = ws / f"{name}.py"
    shutil.copy(FIXTURES / name / f"{name}.py", cfg)
    draw_source(ws / "source.png", **image_kw)
    return cfg


def run_generator(cfg: Path, *args, cwd=None, env=None):
    return subprocess.run([sys.executable, str(GENERATOR), "--config", str(cfg), *args],
                          cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8")
