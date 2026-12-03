"""Build static PoOlympicUnreal web showcase into web/dist/ (Slice 7)."""

from __future__ import annotations

import json
import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
DIST = WEB / "dist"


def _git_short_sha() -> str:
    try:
        out = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL)
        return out.strip()
    except (OSError, subprocess.SubprocessError):
        return "uncommitted"


def build() -> Path:
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True, exist_ok=True)

    for fname in ("index.html", "viewer.html", "diag.html", "style.css", "idle.js", "staticwebapp.config.json"):
        shutil.copy2(WEB / fname, DIST / fname)

    data_out = DIST / "data"
    data_out.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "contracts.lock.json", data_out / "contracts.lock.json")
    shutil.copy2(ROOT / "data" / "world.json", data_out / "world.json")
    shutil.copy2(ROOT / "data" / "events_catalog.json", data_out / "events_catalog.json")
    shutil.copy2(ROOT / "data" / "voices.json", data_out / "voices.json")
    shutil.copy2(ROOT / "agents" / "registry.json", data_out / "registry.json")

    replays_src = ROOT / "data" / "replays"
    if replays_src.is_dir():
        shutil.copytree(replays_src, data_out / "replays", dirs_exist_ok=True)

    unite_out = DIST / "unite"
    unite_out.mkdir(parents=True, exist_ok=True)
    for js_file in (ROOT / "unite").glob("*.gen.js"):
        shutil.copy2(js_file, unite_out / js_file.name)

    ver = {
        "app": "PoOlympicUnreal",
        "version": datetime.now(UTC).strftime("%y%m%d"),
        "commit": _git_short_sha(),
        "unite_contract_version": 3,
        "mujoco": "4.1.0",
    }
    (DIST / "version.json").write_text(json.dumps(ver, indent=2) + "\n", encoding="utf-8")
    print(f"WEB_BUILD_OK: {DIST} (version={ver['version']}, commit={ver['commit']})")
    return DIST


if __name__ == "__main__":
    build()
