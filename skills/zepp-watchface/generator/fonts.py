"""Font lookup that works on Windows, macOS, Linux and in cloud sandboxes.

A font is given by file name ("Barlow-Bold.ttf") or by path. Lookup order:
  1. an existing path (absolute, relative to the config folder, or to the current directory);
  2. the fonts bundled with the skill (skills/zepp-watchface/fonts/);
  3. the operating system font folders, searched recursively.
Set ZEPP_WATCHFACE_NO_SYSTEM_FONTS=1 to use the bundled fonts only (useful to check
that a watch face builds on a machine without the fonts you have installed).
"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from PIL import ImageFont

BUNDLED_DIR = Path(__file__).resolve().parent.parent / "fonts"

DEFAULT_FONT = "BarlowSemiCondensed-Bold.ttf"   # condensed, lining digits: time, date, data
CAPTION_FONT = "Barlow-Regular.ttf"             # preview sheets
CAPTION_FONT_BOLD = "Barlow-Bold.ttf"
ZZZ_FONT = "Pacifico-Regular.ttf"               # rounded script for the sleeping "Z"
CJK_FONTS = {"sc": "ZeppWeekdaySC-Bold.ttf", "tc": "ZeppWeekdayTC-Bold.ttf"}

NO_SYSTEM_ENV = "ZEPP_WATCHFACE_NO_SYSTEM_FONTS"

# Folder that relative font paths are resolved against first (the watch face config's folder,
# set by the generator); then the current directory.
base_dir: Path | None = None


class FontNotFoundError(FileNotFoundError):
    def __init__(self, name: str, searched: list[Path]):
        self.name = name
        self.searched = searched
        where = "\n  ".join(str(p) for p in searched)
        super().__init__(f"font '{name}' not found. Searched:\n  {where}\n"
                         f"Use a file name from one of these folders or an absolute path.")


def _system_dirs() -> list[Path]:
    home = Path.home()
    dirs = []
    windir = os.environ.get("WINDIR") or os.environ.get("SystemRoot")
    if windir:
        dirs.append(Path(windir) / "Fonts")
    local = os.environ.get("LOCALAPPDATA")
    if local:
        dirs.append(Path(local) / "Microsoft" / "Windows" / "Fonts")
    dirs += [Path("/Library/Fonts"), Path("/System/Library/Fonts"), home / "Library" / "Fonts",
             Path("/usr/share/fonts"), Path("/usr/local/share/fonts"),
             home / ".fonts", home / ".local" / "share" / "fonts"]
    return dirs


def font_dirs() -> list[Path]:
    """Folders searched for a font name, bundled folder first."""
    if os.environ.get(NO_SYSTEM_ENV, "") not in ("", "0"):
        return [BUNDLED_DIR]
    return [BUNDLED_DIR] + _system_dirs()


@lru_cache(maxsize=None)
def _index(folder: Path) -> dict[str, Path]:
    found: dict[str, Path] = {}
    if folder.is_dir():
        for p in folder.rglob("*"):
            if p.suffix.lower() in (".ttf", ".ttc", ".otf") and p.is_file():
                found.setdefault(p.name.lower(), p)
    return found


def clear_cache() -> None:
    _index.cache_clear()
    _load.cache_clear()


def find_font(name: str | os.PathLike) -> Path:
    p = Path(name)
    if not p.is_absolute() and base_dir is not None and (base_dir / p).is_file():
        return base_dir / p
    if p.is_file():
        return p
    dirs = font_dirs()
    for d in dirs:
        hit = _index(d).get(p.name.lower())
        if hit:
            return hit
    raise FontNotFoundError(str(name), dirs)


@lru_cache(maxsize=256)
def _load(path: str, size: int, variation: str | None) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(path, size)
    if variation:
        f.set_variation_by_name(variation)
    return f


def load_font(name: str | os.PathLike, size: int, variation: str | None = None) -> ImageFont.FreeTypeFont:
    """Pillow font for `name` at `size` px; `variation` = named instance of a variable font."""
    return _load(str(find_font(name)), int(size), variation)
