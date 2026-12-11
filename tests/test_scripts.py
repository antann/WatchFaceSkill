import json
import subprocess
import sys

from PIL import Image, ImageDraw

from conftest import SKILL, make_workspace, run_generator

SCRIPTS = SKILL / "scripts"
sys.path.insert(0, str(SCRIPTS))


def _py(script, *args, cwd=None):
    return subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)], cwd=cwd,
                          capture_output=True, text=True, encoding="utf-8")


def _disk(path, center=(300, 310), r=250, size=(640, 640)):
    im = Image.new("RGB", size, (255, 255, 255))
    cx, cy = center
    ImageDraw.Draw(im).ellipse((cx - r, cy - r, cx + r, cy + r), fill=(30, 60, 120))
    im.save(path)
    return path


def test_measure_circle_synthetic(tmp_path):
    from measure_circle import measure
    res = measure(_disk(tmp_path / "d.png"))
    assert res["kind"] == "round"
    assert abs(res["center"][0] - 300) <= 3 and abs(res["center"][1] - 310) <= 3
    assert abs(res["radius"] - 250) <= 4


def test_measure_circle_cli_check(tmp_path):
    out = tmp_path / "check.png"
    res = _py("measure_circle.py", _disk(tmp_path / "d.png"), "--check", out)
    assert res.returncode == 0, res.stderr
    assert "IMAGE_CENTER = (" in res.stdout and "IMAGE_RADIUS = " in res.stdout
    assert out.exists()


def _scaffold(ws, *extra):
    ws.mkdir(parents=True, exist_ok=True)
    _disk(ws / "deer.png")
    return _py("new_watchface.py", "--name", "Reindeer", "--folder", "Reindeer", "--image", ws / "deer.png",
               "--workspace", ws, *extra)


def test_new_watchface_scaffold(tmp_path):
    ws = tmp_path / "a b"
    res = _scaffold(ws)
    assert res.returncode == 0, res.stdout + res.stderr
    cfg = ws / "watchfaces" / "reindeer.py"
    text = cfg.read_text(encoding="utf-8")
    assert "IMAGE_CENTER = (300, 310)" in text or "IMAGE_CENTER = (30" in text
    app = json.loads((ws / "Reindeer" / "app.json").read_text(encoding="utf-8"))
    assert app["app"]["appId"] == 0
    assert app["targets"]["active2"]["designWidth"] == 466
    assert (ws / "Reindeer" / "watchface" / "index.js").exists()
    before = cfg.read_text(encoding="utf-8")
    again = _scaffold(ws)
    assert again.returncode == 1
    assert cfg.read_text(encoding="utf-8") == before


def test_new_watchface_app_id_and_names(tmp_path):
    ws = tmp_path / "w"
    res = _scaffold(ws, "--app-id", "12345", "--name-sc", "驯鹿")
    assert res.returncode == 0, res.stderr
    app = json.loads((ws / "Reindeer" / "app.json").read_text(encoding="utf-8"))
    assert app["app"]["appId"] == 12345
    assert app["i18n"]["zh-CN"]["appName"] == "驯鹿"
    assert app["i18n"]["zh-TW"]["appName"] == "Reindeer"


def test_new_then_generate(tmp_path):
    ws = tmp_path / "a b"
    assert _scaffold(ws).returncode == 0
    res = run_generator(ws / "watchfaces" / "reindeer.py", "--previews-only")
    assert res.returncode == 0, res.stderr
    assert (ws / "previews" / "Reindeer" / "digital_normal.png").exists()


def test_frame_sheet(tmp_path):
    cfg = make_workspace(tmp_path)
    text = cfg.read_text(encoding="utf-8").replace('title="Digital",',
                                                   'title="Digital", snowfall=dict(frames=8, fps=8),')
    cfg.write_text(text, encoding="utf-8")
    out = tmp_path / "sheet.png"
    res = _py("frame_sheet.py", "--config", cfg, "--variant", "digital", "--box", "100,100,160,140",
              "--zoom", "3", "--times", "0,0.5", "--out", out)
    assert res.returncode == 0, res.stdout + res.stderr
    assert "snow" in res.stdout
    with Image.open(out) as im:
        assert im.size == (2 * 60 * 3 + 4, 40 * 3)
