#!/usr/bin/env python3
"""
Create the skeleton of a new Zepp OS watch face in a workspace folder:
  <workspace>/<Folder>/app.json, app.js, watchface/index.js   (from the skill templates)
  <workspace>/watchfaces/<slug>.py                             (config for the generator,
                                                                usable circle already measured)
It never overwrites: if the project folder or the config exists, it stops.

Usage:
    python new_watchface.py --name "Reindeer" --folder Reindeer --image reindeer.jpg \\
        [--app-id 12345] [--name-en ...] [--name-sc ...] [--name-tc ...] [--workspace .] \\
        [--target active2 --screen 466 --preview 314 --device "Amazfit Active 2"]

--app-id: create the watch face in the Zepp Console first and copy the number from the URL
(...watchface?id=NNNNN). Without it the appId stays 0 and must be set before publishing.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
from pathlib import Path
from string import Template

SKILL = Path(__file__).resolve().parent.parent
TEMPLATES = SKILL / "templates"
GENERATOR = SKILL / "generator" / "watchface_generator.py"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from measure_circle import measure  # noqa: E402


def slug_from(folder: str) -> str:
    s = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", folder)
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def rel(path: Path, start: Path) -> str:
    """Path relative to start (posix), or absolute if on another drive."""
    try:
        return Path(os.path.relpath(path, start)).as_posix()
    except ValueError:
        return path.as_posix()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", required=True, help="watch face name")
    ap.add_argument("--folder", required=True, help="Zeus project folder, e.g. Reindeer")
    ap.add_argument("--image", required=True, help="source image")
    ap.add_argument("--app-id", type=int, default=0, help="appId from the Zepp Console (default 0 = to set)")
    ap.add_argument("--workspace", default=".", help="folder that will hold the project and watchfaces/")
    ap.add_argument("--slug", help="config name (default: from the folder)")
    ap.add_argument("--name-en"); ap.add_argument("--name-sc"); ap.add_argument("--name-tc")
    ap.add_argument("--target", default="active2")
    ap.add_argument("--screen", type=int, default=466, help="designWidth = screen side in px")
    ap.add_argument("--preview", type=int, default=314, help="side of preview.png")
    ap.add_argument("--device", default="Amazfit Active 2")
    a = ap.parse_args()

    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", a.folder):
        sys.exit("--folder: letters, digits, '_' or '-' only, no spaces")
    ws = Path(a.workspace).resolve()
    image = Path(a.image).resolve()
    if not image.is_file():
        sys.exit(f"image not found: {image}")
    slug = a.slug or slug_from(a.folder)
    project = ws / a.folder
    config = ws / "watchfaces" / f"{slug}.py"
    for p in (project, config):
        if p.exists():
            print(f"already exists: {p} (not overwriting)")
            sys.exit(1)

    res = measure(image)

    # ---- Zeus project
    (project / "watchface").mkdir(parents=True)
    shutil.copy(TEMPLATES / "app.js", project / "app.js")
    shutil.copy(TEMPLATES / "watchface" / "index.js", project / "watchface" / "index.js")
    app = json.loads((TEMPLATES / "app.json").read_text(encoding="utf-8").replace("__SCREEN__", str(a.screen)))
    app["app"].update(appId=a.app_id, appName=a.name, description=f"{a.name} watch face for {a.device}")
    target = app["targets"].pop("__TARGET__")
    app["targets"][a.target] = target
    en = a.name_en or a.name
    app["i18n"] = {
        "en-US": {"appName": en},
        "zh-CN": {"appName": a.name_sc or en},
        "zh-TW": {"appName": a.name_tc or en},
    }
    (project / "app.json").write_text(json.dumps(app, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # ---- generator config
    if res["kind"] == "round":
        note = (f"round illustration on background {res['background']}, measured by measure_circle.py; "
                f"fitted radius {res['fitted_radius']}, reduced to leave no background crescent")
    else:
        note = "full image: central square crop"
    cfg_dir = config.parent
    text = Template((TEMPLATES / "config.py").read_text(encoding="utf-8")).substitute(
        NAME=a.name, DEVICE=a.device, IMAGE=rel(image, cfg_dir), PROJECT=rel(project, cfg_dir),
        PREVIEWS=rel(ws / "previews" / a.folder, cfg_dir), TARGET=a.target, W=a.screen,
        PREVIEW=a.preview, MEASURE=note, CENTER=tuple(res["center"]), RADIUS=res["radius"],
        GENERATOR=GENERATOR.as_posix(), CONFIG=config.as_posix(),
        MEASURE_SCRIPT=(SKILL / "scripts" / "measure_circle.py").as_posix())
    cfg_dir.mkdir(parents=True, exist_ok=True)
    config.write_text(text, encoding="utf-8")

    print(f"Created project  {project}")
    print(f"Created config   {config}")
    print(f"Image {image.name}: {res['kind']}, IMAGE_CENTER={tuple(res['center'])}, IMAGE_RADIUS={res['radius']}")
    if not a.app_id:
        print("appId = 0: set it in app.json once the watch face exists in the Zepp Console")
    print("Next steps:")
    print(f'  python "{GENERATOR}" --config "{config}" --previews-only')
    print(f"  look at {ws / 'previews' / a.folder}/*.png, move time/date in VARIANTS, repeat")
    print(f'  python "{GENERATOR}" --config "{config}" --variant digital')
    print(f'  node "{SKILL / "scripts" / "smoke_test.mjs"}" "{project}"')


if __name__ == "__main__":
    main()
