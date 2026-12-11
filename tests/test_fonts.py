import shutil

import pytest
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw

import fonts
from fonts import (CJK_FONTS, DEFAULT_FONT, FontNotFoundError, find_font, font_dirs,
                   load_font)

WEEKDAY_CHARS = "周週一二三四五六日"


@pytest.fixture(autouse=True)
def _clear_cache():
    fonts.clear_cache()
    yield
    fonts.clear_cache()


def test_find_bundled_font():
    assert find_font(DEFAULT_FONT).parent.name == "fonts"


def test_absolute_path_wins(tmp_path):
    copy = tmp_path / "x.ttf"
    shutil.copy(find_font(DEFAULT_FONT), copy)
    assert find_font(str(copy)) == copy


def test_missing_font_lists_dirs():
    with pytest.raises(FontNotFoundError) as e:
        find_font("nope.ttf")
    msg = str(e.value)
    assert "nope.ttf" in msg
    assert str(fonts.BUNDLED_DIR) in msg


def test_no_system_fonts_env(monkeypatch):
    monkeypatch.setenv("ZEPP_WATCHFACE_NO_SYSTEM_FONTS", "1")
    assert font_dirs() == [fonts.BUNDLED_DIR]
    assert find_font(DEFAULT_FONT).exists()


@pytest.mark.parametrize("lang", ["sc", "tc"])
def test_cjk_subset_has_weekdays(lang):
    cmap = TTFont(find_font(CJK_FONTS[lang])).getBestCmap()
    missing = [c for c in WEEKDAY_CHARS if ord(c) not in cmap]
    assert missing == []


def test_lining_digits():
    f = load_font(DEFAULT_FONT, 100)

    def bottom(ch):
        im = Image.new("L", (200, 200))
        ImageDraw.Draw(im).text((20, 20), ch, font=f, fill=255)
        return im.getbbox()[3]

    base = bottom("0")
    for ch in "3479":
        assert abs(bottom(ch) - base) <= 1, ch
