import subprocess
import sys
import zipfile

from conftest import ROOT


def test_zip_layout(tmp_path):
    res = subprocess.run([sys.executable, str(ROOT / "tools" / "package_skill.py"), "--out", str(tmp_path)],
                         capture_output=True, text=True)
    assert res.returncode == 0, res.stderr
    names = zipfile.ZipFile(tmp_path / "zepp-watchface.zip").namelist()
    for need in ("zepp-watchface/SKILL.md", "zepp-watchface/generator/watchface_generator.py",
                 "zepp-watchface/fonts/OFL.txt", "zepp-watchface/templates/watchface/index.js",
                 "zepp-watchface/LICENSE"):
        assert need in names
    assert all(n.startswith("zepp-watchface/") for n in names)
    assert not any("__pycache__" in n or n.endswith(".pyc") for n in names)
