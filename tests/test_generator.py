import datetime as dt
import importlib
import os

import pytest
from PIL import Image

from conftest import make_workspace, run_generator


def _ok(res):
    assert res.returncode == 0, res.stdout + res.stderr
    return res


@pytest.fixture(scope="module")
def full_run(tmp_path_factory):
    cfg = make_workspace(tmp_path_factory.mktemp("full"))
    res = _ok(run_generator(cfg, "--variant", "digital"))
    return cfg.parent, res


def test_missing_keys_named(tmp_path):
    cfg = make_workspace(tmp_path)
    text = cfg.read_text(encoding="utf-8").replace("STYLES = {", "_STYLES = {")
    cfg.write_text(text, encoding="utf-8")
    res = run_generator(cfg, "--previews-only")
    assert res.returncode != 0
    assert "STYLES" in res.stderr + res.stdout


def test_paths_relative_to_config(tmp_path):
    cfg = make_workspace(tmp_path, folder="my dir")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    _ok(run_generator(cfg, "--previews-only", cwd=elsewhere))
    assert (tmp_path / "my dir" / "previews" / "Mini" / "digital_normal.png").exists()
    assert not (tmp_path / "my dir" / "Mini").exists()        # previews only: project untouched


def test_full_run_writes_project(full_run):
    ws, _ = full_run
    layout = (ws / "Mini" / "watchface" / "layout.js").read_text(encoding="utf-8")
    assert "time:" in layout and "heart:" in layout and "aodDecoration:" in layout
    images = ws / "Mini" / "assets" / "active2.r" / "images"
    assert len(list((images / "week_sc").glob("*.png"))) == 7
    assert (images / "ic_heart.png").exists() and (images / "ic_steps.png").exists()
    assert len(list((images / "weather").glob("*.png"))) == 29
    with Image.open(images / "preview.png") as im:
        assert im.size == (314, 314)


def test_previews_written(full_run):
    ws, _ = full_run
    prev = ws / "previews" / "Mini"
    for name in ("background_466x466.png", "digital_normal.png", "digital_aod.png", "analog_normal.png",
                 "variants.png", "aod.png", "real_size.png", "preview_360x360.png", "weather_icons.png"):
        assert (prev / name).exists(), name


def test_aod_budget(full_run):
    _, res = full_run
    lines = [l for l in res.stdout.splitlines() if "AOD lit pixels" in l]
    assert len(lines) == 2
    for l in lines:
        pct = float(l.split("AOD lit pixels:")[1].split("%")[0])
        assert pct <= 10.0, l


@pytest.mark.parametrize("kw", [dict(mode="RGBA"), dict(mode="P"), dict(size=(800, 500))])
def test_odd_source_images(tmp_path, kw):
    cfg = make_workspace(tmp_path, **kw)
    if "size" in kw:
        text = cfg.read_text(encoding="utf-8").replace("IMAGE_CENTER = (300, 300)", "IMAGE_CENTER = (400, 250)")
        text = text.replace("IMAGE_RADIUS = 280", "IMAGE_RADIUS = 230")
        cfg.write_text(text, encoding="utf-8")
    _ok(run_generator(cfg, "--previews-only"))
    with Image.open(cfg.parent / "previews" / "Mini" / "background_466x466.png") as im:
        assert im.mode == "RGB" and im.size == (466, 466)


def test_round_other_size(tmp_path):
    cfg = make_workspace(tmp_path)
    text = cfg.read_text(encoding="utf-8").replace('PROJECT = "Mini"', 'PROJECT = "Mini"\nW = 480\nPREVIEW_SIZE = 320')
    cfg.write_text(text, encoding="utf-8")
    _ok(run_generator(cfg, "--variant", "analog"))
    with Image.open(cfg.parent / "previews" / "Mini" / "background_480x480.png") as im:
        assert im.size == (480, 480)
    with Image.open(cfg.parent / "Mini" / "assets" / "active2.r" / "images" / "preview.png") as im:
        assert im.size == (320, 320)
    layout = (cfg.parent / "Mini" / "watchface" / "layout.js").read_text(encoding="utf-8")
    assert "cx: 240" in layout


def test_unknown_style_named(tmp_path):
    cfg = make_workspace(tmp_path)
    text = cfg.read_text(encoding="utf-8").replace('date=("small", (W // 2, 180)),', 'date=("nope", (W // 2, 180)),')
    cfg.write_text(text, encoding="utf-8")
    res = run_generator(cfg, "--previews-only")
    assert res.returncode == 2
    assert "Traceback" not in res.stderr
    assert "nope" in res.stderr and "digital" in res.stderr


def test_unknown_variant_key_named(tmp_path):
    cfg = make_workspace(tmp_path)
    text = cfg.read_text(encoding="utf-8").replace('seconds="small",', 'secnds="small",')
    cfg.write_text(text, encoding="utf-8")
    res = run_generator(cfg, "--previews-only")
    assert res.returncode == 2
    assert "secnds" in res.stderr and "Traceback" not in res.stderr


def test_font_path_relative_to_config(tmp_path):
    import shutil
    import fonts
    cfg = make_workspace(tmp_path)
    (cfg.parent / "myfonts").mkdir()
    shutil.copy(fonts.find_font(fonts.DEFAULT_FONT), cfg.parent / "myfonts" / "Custom.ttf")
    text = cfg.read_text(encoding="utf-8").replace('PROJECT = "Mini"', 'PROJECT = "Mini"\nFONT = "myfonts/Custom.ttf"')
    cfg.write_text(text, encoding="utf-8")
    other = tmp_path / "other"
    other.mkdir()
    res = run_generator(cfg, "--previews-only", cwd=other)
    assert res.returncode == 0, res.stderr
