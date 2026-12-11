import shutil
import subprocess
import sys

import pytest

from conftest import SKILL

pytestmark = pytest.mark.skipif(sys.platform != "win32" or shutil.which("powershell") is None,
                                reason="Windows PowerShell 5.1 only")


def test_build_ps1_survives_stderr(tmp_path):
    """A fake zeus that writes to stderr (like npm/zeus warnings) must not abort build.ps1 in PS 5.1."""
    proj = tmp_path / "my project" / "Face"
    proj.mkdir(parents=True)
    (proj / "app.json").write_text('{"app": {"appId": 1234567}}', encoding="utf-8")
    work = tmp_path / "work dir"
    bin_dir = work / "zeus" / "node_modules" / ".bin"
    bin_dir.mkdir(parents=True)
    (bin_dir / "zeus.cmd").write_text(
        "@echo off\r\necho npm WARN deprecated something 1>&2\r\nmkdir dist\r\necho zab> dist\\face.zab\r\n",
        encoding="ascii")
    res = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                          str(SKILL / "scripts" / "build.ps1"), "-Project", str(proj), "-WorkDir", str(work)],
                         capture_output=True, text=True)
    assert res.returncode == 0, res.stdout + res.stderr
    assert "== OK:" in res.stdout
