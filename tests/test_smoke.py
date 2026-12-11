import shutil
import subprocess

import pytest

from conftest import SKILL, make_workspace, run_generator

SMOKE = SKILL / "scripts" / "smoke_test.mjs"
TEMPLATES = SKILL / "templates"
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def _project(tmp_path, variant="digital"):
    """Generate the fixture into a folder with a space and add the template app.json/app.js/index.js."""
    cfg = make_workspace(tmp_path, folder="with space")
    proj = cfg.parent / "Mini"
    (proj / "watchface").mkdir(parents=True)
    shutil.copy(TEMPLATES / "app.js", proj / "app.js")
    shutil.copy(TEMPLATES / "watchface" / "index.js", proj / "watchface" / "index.js")
    app = (TEMPLATES / "app.json").read_text(encoding="utf-8").replace("__TARGET__", "active2")
    (proj / "app.json").write_text(app.replace("__SCREEN__", "466"), encoding="utf-8")
    res = run_generator(cfg, "--variant", variant)
    assert res.returncode == 0, res.stderr
    return proj


def _smoke(proj):
    return subprocess.run(["node", str(SMOKE), str(proj)], capture_output=True, text=True, encoding="utf-8")


@pytest.mark.parametrize("variant", ["digital", "analog"])
def test_smoke_ok(tmp_path, variant):
    res = _smoke(_project(tmp_path, variant))
    assert res.returncode == 0, res.stdout + res.stderr
    assert res.stdout.strip().splitlines()[-1].startswith("OK")


def test_smoke_detects_missing_image(tmp_path):
    proj = _project(tmp_path)
    (proj / "assets" / "active2.r" / "images" / "time" / "5.png").unlink()
    res = _smoke(proj)
    assert res.returncode != 0
    assert "time/5.png" in res.stdout
    assert res.stdout.strip().splitlines()[-1].startswith("FAIL")
