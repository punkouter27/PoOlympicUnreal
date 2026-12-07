"""Slice 4 integration tests: MuJoCo 4.1.0 reference execution across all 11 events & R14 refusal."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools.olympicsim.arena import (
    DEFAULT_STAND_POLICY,
    DEFAULT_WALK_POLICY,
    UNITE_ROOT,
    UnitePolicy,
    run_heat,
)
from tools.olympicsim.rules import BYE, PLAYABLE_EVENTS


@pytest.mark.parametrize("spec", PLAYABLE_EVENTS, ids=[f"E{e.number:02d}_{e.slug}" for e in PLAYABLE_EVENTS])
def test_all_11_events_run_in_mujoco_410(spec):
    """Every playable event simulates cleanly in MuJoCo 4.1.0 across available UNITE creatures + BYE."""
    if not (UNITE_ROOT / "creatures" / "unitree_r1_a5" / "scene.xml").is_file():
        pytest.skip("Local UNITE checkout absent")

    desired = ["unitree_r1_a5", "matt", "zombie", "grandma", "kim", "unitree_r1_a5", "kim", BYE]
    entrants = [
        cid if (cid == BYE or (UNITE_ROOT / "creatures" / cid / "scene.xml").is_file()) else "unitree_r1_a5"
        for cid in desired
    ]
    outcome, replay = run_heat(
        spec.number,
        entrants,
        allow_zero_action=True,
        duration_override_s=0.2,
        seed=42,
        record_replay=(spec.number == 1),
    )
    assert outcome.completed
    assert len(outcome.results) == 8
    assert sum(1 for r in outcome.results if r.creature_id == BYE) == 1
    if spec.number == 1:
        assert replay is not None
        assert len(replay["lanes"]) == 8
        assert replay["lanes"][0]["frames"]


def test_unite_policy_refuses_corrupt_sidecar_r14(tmp_path: Path):
    """R14: Arena policy loader refuses missing or tampered sidecars."""
    fake_onnx = tmp_path / "bad.onnx"
    fake_onnx.write_bytes(b"not-an-onnx")
    with pytest.raises(ValueError, match="policy incompatible"):
        UnitePolicy("unitree_r1_a5", fake_onnx, require_portable=False)

    fake_sidecar = tmp_path / "bad.json"
    fake_sidecar.write_text(json.dumps({"interface_sha256": "0" * 64}), encoding="utf-8")
    with pytest.raises(ValueError, match="policy incompatible"):
        UnitePolicy("unitree_r1_a5", fake_onnx, require_portable=False)


def test_portable_r1_brains_run_live_in_e01_when_unite_present():
    if not (UNITE_ROOT / "creatures" / "unitree_r1_a5" / "scene.xml").is_file():
        pytest.skip("Local UNITE checkout absent")
    for onnx_path in (DEFAULT_STAND_POLICY, DEFAULT_WALK_POLICY):
        pol = UnitePolicy("unitree_r1_a5", onnx_path, require_portable=True)
        entrants = ["unitree_r1_a5", BYE, BYE, BYE, BYE, BYE, BYE, BYE]
        outcome, replay = run_heat(
            1, entrants, policies={"unitree_r1_a5": pol}, duration_override_s=2.0, record_replay=True
        )
        r1_res = next(r for r in outcome.results if r.lane == 0)
        assert not r1_res.fell, f"Expected {onnx_path.parent.name} to remain upright for 2s in E01, got {r1_res}"
        assert r1_res.survival_s >= 1.9
        assert replay is not None and len(replay["lanes"][0]["frames"]) >= 40
