"""Slice 7 tests: Static Web Showcase build, Mobile Unreal config, and Legacy Retirement Audit."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_web_showcase_build_and_assets():
    res = subprocess.run([sys.executable, str(ROOT / "web" / "build.py")], check=False, cwd=ROOT, capture_output=True, text=True)
    assert res.returncode == 0, res.stderr + res.stdout
    dist = ROOT / "web" / "dist"
    for rel in (
        "index.html",
        "viewer.html",
        "diag.html",
        "style.css",
        "idle.js",
        "staticwebapp.config.json",
        "version.json",
        "data/contracts.lock.json",
        "data/world.json",
        "data/events_catalog.json",
        "data/voices.json",
        "data/registry.json",
        "unite/unitree_r1_a5.gen.js",
        "unite/matt.gen.js",
        "unite/kim.gen.js",
        "unite/grandma.gen.js",
        "unite/zombie.gen.js",
    ):
        assert (dist / rel).is_file(), f"Missing web dist artifact: {rel}"

    # Verify responsive viewport meta tag for mobile screens (390x844)
    for page in ("index.html", "viewer.html", "diag.html"):
        html = (dist / page).read_text(encoding="utf-8")
        assert 'name="viewport"' in html

    ver = json.loads((dist / "version.json").read_text(encoding="utf-8"))
    assert ver["app"] == "PoOlympicUnreal"
    assert ver["unite_contract_version"] == 3
    assert ver["mujoco"] == "4.1.0"


def test_mobile_unreal_configuration():
    engine_ini = (ROOT / "Config" / "DefaultEngine.ini").read_text(encoding="utf-8")
    assert "AndroidRuntimeSettings" in engine_ini
    assert "UIScaleRule=ShortestSide" in engine_ini
    assert "bSupportsVulkan=True" in engine_ini

    scalability_ini = (ROOT / "Config" / "DefaultScalability.ini").read_text(encoding="utf-8")
    assert "GlobalIlluminationQuality@0" in scalability_ini
    assert (ROOT / "tools" / "android" / "package_android.ps1").is_file()


def test_legacy_retirement_audit_complete():
    audit = (ROOT / "docs" / "legacy_migration.md").read_text(encoding="utf-8")
    for required in ("test_MATT_Avaturn.glb", "Stadium_UE5.glb", "EventProps_UE5.glb", "voices.json", "unitree_r1_a5"):
        assert required in audit
    assert (ROOT / "source_art" / "characters" / "matt" / "test_MATT_Avaturn.glb").is_file()
    assert (ROOT / "docs" / "ROADMAP.md").is_file()
    assert (ROOT / "docs" / "PRD.md").is_file()
    assert (ROOT / "SPEC.md").is_file()
