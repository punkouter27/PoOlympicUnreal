"""Slice 0 UNITE v3.1 contract, lock, refusal, anti-leak, world, and asset migration tests."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
UNITE_ROOT = ROOT.parent / "PoPunkouterSoftware" / "docs" / "unite"
EXPECTED_CREATURES = ["unitree_r1_a5"]
EXPECTED_BRAINS = ["r1_stand_v5_portable", "r1_walk_v12_portable"]
HUMANOID_IFACE_16 = "baa53c0e2ab34bc8"


def _load_gen_module(cid: str):
    mod_path = ROOT / "unite" / f"{cid}.gen.py"
    assert mod_path.is_file(), f"Missing generated contract module: {mod_path}"
    spec = importlib.util.spec_from_file_location(f"unite_gen_{cid}", mod_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_contracts_lock_contains_adopted_humanoid():
    lock_path = ROOT / "contracts.lock.json"
    assert lock_path.is_file()
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    assert lock["lock_version"] == 2
    by_id = {c["id"]: c for c in lock["creatures"]}
    assert set(by_id) == set(EXPECTED_CREATURES)
    for cid in EXPECTED_CREATURES:
        assert cid in by_id, f"Missing locked creature {cid}"
        entry = by_id[cid]
        assert entry["contract_version"] == 3
        assert entry["mujoco"] == "4.1.0"
        assert entry["n_obs"] == 131
        assert entry["n_action"] == 28
        hashes = entry["hashes"]
        assert hashes["interface_sha256_16"] == HUMANOID_IFACE_16
        assert hashes["interface_sha256"].startswith(HUMANOID_IFACE_16)
        assert len(hashes["morphology_sha256"]) == 64
        assert len(hashes["physics_sha256"]) == 64


@pytest.mark.parametrize("cid", EXPECTED_CREATURES)
def test_generated_runtimes_exist_and_match_lock(cid: str):
    lock = json.loads((ROOT / "contracts.lock.json").read_text(encoding="utf-8"))
    entry = next(c for c in lock["creatures"] if c["id"] == cid)
    hashes = entry["hashes"]

    for ext in ("py", "h", "js"):
        assert (ROOT / "unite" / f"{cid}.gen.{ext}").is_file()

    mod = _load_gen_module(cid)
    assert mod.N_OBS == 131
    assert mod.N_ACTION == 28
    assert mod.CONTRACT_VERSION == 3
    assert mod.INTERFACE_SHA256 == hashes["interface_sha256"]
    assert mod.MORPHOLOGY_SHA256 == hashes["morphology_sha256"]
    assert mod.PHYSICS_SHA256 == hashes["physics_sha256"]


@pytest.mark.parametrize("cid", EXPECTED_CREATURES)
def test_corrupt_sidecar_is_refused_r14(cid: str):
    """R14 + R41: Loader refuses mismatched hashes and non-portable sidecars when required."""
    mod = _load_gen_module(cid)
    valid = {
        "contract_version": mod.CONTRACT_VERSION,
        "interface_sha256": mod.INTERFACE_SHA256,
        "morphology_sha256": mod.MORPHOLOGY_SHA256,
        "physics_sha256": mod.PHYSICS_SHA256,
        "n_obs": mod.N_OBS,
        "n_action": mod.N_ACTION,
        "portable": True,
    }
    assert mod.verify_sidecar(valid, require_portable=True) == []

    for field in ("interface_sha256", "morphology_sha256", "physics_sha256"):
        corrupt = dict(valid)
        corrupt[field] = "0" * 64
        errs = mod.verify_sidecar(corrupt)
        assert errs, f"verify_sidecar failed to refuse corrupted {field} for {cid}"

    non_portable = dict(valid, portable=False)
    assert mod.verify_sidecar(non_portable, require_portable=True)


@pytest.mark.parametrize("cid", EXPECTED_CREATURES)
def test_golden_obs_parity_when_unite_present_r12(cid: str):
    """R12: Generated 131-float observation builder reproduces UNITE golden within 1e-5."""
    golden_path = UNITE_ROOT / "creatures" / cid / "golden_role_obs.npz"
    if not golden_path.is_file():
        pytest.skip("Local UNITE checkout absent (CI runs from lock only per R26)")

    mod = _load_gen_module(cid)
    g = np.load(golden_path)
    max_err = 0.0
    for i in range(len(g["obs"])):
        jp = json.loads(str(g["joint_pos_json"][i]))
        jv = json.loads(str(g["joint_vel_json"][i]))
        got = mod.build_obs(
            joint_pos=jp,
            joint_vel=jv,
            pelvis_quat=g["pelvis_quat"][i],
            pelvis_angvel=g["pelvis_angvel"][i],
            prev_action=g["prev_action"][i],
            command=g["command"][i],
            gait_phase=float(g["gait_phase"][i]),
        )
        err = float(np.max(np.abs(np.asarray(got, dtype=np.float64) - g["obs"][i])))
        max_err = max(max_err, err)
    assert max_err <= 1e-5, f"{cid} golden parity drift: max_err={max_err}"


def test_no_onnx_without_valid_sidecar_r23():
    """R23 + R41 + R52: Every .onnx lives in unite/brains/<name>/ with a 4-file portable UNITE package."""
    app_cfg = json.loads((ROOT / "unite.app.json").read_text(encoding="utf-8"))
    assert app_cfg["brains_dir"] == "unite/brains"
    brains_root = (ROOT / app_cfg["brains_dir"]).resolve()

    lock = json.loads((ROOT / "contracts.lock.json").read_text(encoding="utf-8"))
    valid_ifaces = {c["hashes"]["interface_sha256"] for c in lock["creatures"]}
    mod = _load_gen_module("unitree_r1_a5")

    found_names: set[str] = set()
    for onnx_path in ROOT.rglob("*.onnx"):
        if any(part in {".venv", "Plugins", "Intermediate", "Saved"} for part in onnx_path.parts):
            continue
        assert onnx_path.resolve().is_relative_to(brains_root), f"R52 violation: {onnx_path} outside unite/brains/"
        pkg_dir = onnx_path.parent
        found_names.add(pkg_dir.name)
        for req_name in ("policy.onnx", "policy.json", "policy.training.json", "train_log.csv"):
            assert (pkg_dir / req_name).is_file(), f"R52 package missing {req_name} in {pkg_dir}"
        sidecar = onnx_path.with_suffix(".json")
        meta = json.loads(sidecar.read_text(encoding="utf-8"))
        assert meta.get("interface_sha256") in valid_ifaces, (
            f"R23 violation: {onnx_path} sidecar interface_sha256 matches no locked contract"
        )
        assert mod.verify_sidecar(meta, require_portable=True) == [], (
            f"R41 violation: {onnx_path} failed require_portable check"
        )
    assert found_names == set(EXPECTED_BRAINS)


def test_world_json_real_earth_invariants_r19_r37():
    world = json.loads((ROOT / "data" / "world.json").read_text(encoding="utf-8"))
    assert world["gravity"] == [0.0, 0.0, -9.81]
    assert world["mujoco_version"] == "4.1.0"
    assert abs(world["timestep"] * world["decimation"] - world["control_dt"]) < 1e-9
    assert world["condim"] == 3
    assert world["terrain_slope_max_deg"] <= 8.0
    assert world["terrain_rough_max_m"] <= 0.03
    assert world["action_latency_ms"] <= 20.0
    assert set(world["creatures"]) == set(EXPECTED_CREATURES)


def test_migrated_legacy_assets_and_voices():
    catalog = json.loads((ROOT / "data" / "events_catalog.json").read_text(encoding="utf-8"))
    event_nums = {e["number"] for e in catalog["events"]}
    playable_11 = {1, 5, 8, 9, 10, 11, 12, 13, 14, 19, 27}
    assert playable_11.issubset(event_nums)

    voices = json.loads((ROOT / "data" / "voices.json").read_text(encoding="utf-8"))
    voice_ids = {c["id"] for c in voices["characters"]}
    assert {"unitree_r1_a5", "matt", "zombie", "grandma", "kim"}.issubset(voice_ids)

    wavs = list((ROOT / "Content" / "Audio").rglob("*.wav"))
    assert len(wavs) >= 40, f"Expected migrated legacy WAVs, found {len(wavs)}"
    assert (ROOT / "tools" / "blender" / "stadium" / "stadium.blend").is_file()
    assert (ROOT / "tools" / "blender" / "props" / "event_props.blend").is_file()
    assert (ROOT / "data" / "venues.json").is_file()
