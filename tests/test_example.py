import re
import shutil
import subprocess
import sys

from conftest import ROOT, run_generator

EXAMPLE = ROOT / "examples" / "night-mountains"


def test_example_builds(tmp_path):
    work = tmp_path / "night mountains"
    shutil.copytree(EXAMPLE, work, ignore=shutil.ignore_patterns("previews", "source.png"))
    made = subprocess.run([sys.executable, str(work / "make_image.py")], capture_output=True, text=True)
    assert made.returncode == 0, made.stderr
    res = run_generator(work / "night_mountains.py", "--previews-only")
    assert res.returncode == 0, res.stderr
    found = int(re.search(r"twinkle lights found: (\d+)", res.stdout).group(1))
    assert found >= 5
    for pct in re.findall(r"AOD lit pixels:\s*([\d.]+)%", res.stdout):
        assert float(pct) <= 10.0
    assert (work / "previews" / "NightMountains" / "animated_animation.gif").exists()


def test_example_source_is_reproducible(tmp_path):
    shutil.copy(EXAMPLE / "make_image.py", tmp_path / "make_image.py")
    subprocess.run([sys.executable, str(tmp_path / "make_image.py")], check=True, capture_output=True)
    # pixels, not bytes: PNG compression may differ between zlib/Pillow versions
    import numpy as np
    from PIL import Image
    new = np.asarray(Image.open(tmp_path / "source.png").convert("RGB")).astype(int)
    old = np.asarray(Image.open(EXAMPLE / "source.png").convert("RGB")).astype(int)
    assert new.shape == old.shape
    assert np.abs(new - old).mean() < 1.0
