"""Slice 3 tests: Headless Blender UE5 stadium & prop exports + 88 lane anchors."""

from __future__ import annotations

import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLAYABLE_EVENTS = [1, 5, 8, 9, 10, 11, 12, 13, 14, 19, 27]


def _assert_valid_glb(path: Path, min_bytes: int):
    assert path.is_file(), f"Missing GLB export: {path}"
    raw = path.read_bytes()
    assert len(raw) >= min_bytes, f"{path} too small: {len(raw)} bytes"
    magic, version, total_len = struct.unpack_from("<4sII", raw, 0)
    assert magic == b"glTF", f"Invalid glTF magic in {path}: {magic!r}"
    assert version == 2, f"Expected glTF v2 in {path}, got {version}"
    assert total_len == len(raw), f"GLB length mismatch in {path}: {total_len} != {len(raw)}"


def test_ue5_stadium_and_props_glb_exports():
    _assert_valid_glb(ROOT / "Content" / "Environments" / "Stadium" / "Stadium_UE5.glb", min_bytes=100_000)
    _assert_valid_glb(ROOT / "Content" / "Environments" / "Props" / "EventProps_UE5.glb", min_bytes=5_000)


def test_blender_export_report_and_88_lane_anchors():
    report_path = ROOT / "data" / "stadium_export_report.json"
    assert report_path.is_file()
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["stadium"]["playable_event_anchors_verified"] == 88
    assert report["stadium"]["scene_objects"] > 50
    props = set(report["props"]["prop_objects"])
    assert {"PoolCube", "SlalomPole", "CrabRail", "FinishArch_Crossbar", "StartBlock"}.issubset(props)

    venues = json.loads((ROOT / "data" / "venues.json").read_text(encoding="utf-8"))
    for ev in PLAYABLE_EVENTS:
        ev_key = f"{ev:02d}"
        assert ev_key in venues["events"], f"Missing event {ev_key} in venues.json"
        lanes = venues["events"][ev_key]["lanes"]
        assert len(lanes) == 8, f"Event {ev_key} must define 8 lanes"
        for lane in lanes:
            assert len(lane["pos"]) == 3
            assert "yaw_deg" in lane
