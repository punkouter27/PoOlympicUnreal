"""MuJoCo 4.1.0 UNITE v3.1 reference arena runner for all 11 PoOlympicUnreal events (Slice 4).

Uses UNITE creatures strictly by path (R1, R26-R27), generated contract loaders in `unite/<id>.gen.py`
(R6-R14), and `data/world.json` real-Earth parameters (R18-R19, R37).
"""

from __future__ import annotations

import importlib.util
import json
import math
from collections.abc import Sequence
from pathlib import Path

import mujoco
import numpy as np
import onnxruntime as ort

from .rules import (
    BYE,
    ENTRANT_COUNT,
    EventSpec,
    HeatOutcome,
    LaneResult,
    get_event_spec,
    rank_heat,
)

ROOT = Path(__file__).resolve().parents[2]
UNITE_ROOT = ROOT.parent / "PoPunkouterSoftware" / "docs" / "unite"
WORLD_JSON = ROOT / "data" / "world.json"
BRAINS_DIR = ROOT / "unite" / "brains"
DEFAULT_WALK_POLICY = BRAINS_DIR / "r1_walk_v12_portable" / "policy.onnx"
DEFAULT_STAND_POLICY = BRAINS_DIR / "r1_stand_v5_portable" / "policy.onnx"

_GEN_CACHE: dict[str, object] = {}


def load_creature_contract(creature_id: str):
    if creature_id not in _GEN_CACHE:
        path = ROOT / "unite" / f"{creature_id}.gen.py"
        if not path.is_file():
            raise FileNotFoundError(f"Creature '{creature_id}' is not adopted (missing {path})")
        spec = importlib.util.spec_from_file_location(f"poolympic_unite_{creature_id}", path)
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _GEN_CACHE[creature_id] = mod
    return _GEN_CACHE[creature_id]


class UnitePolicy:
    """Verified ONNX Runtime CPU policy wrapper with R14/R41 sidecar refusal."""

    def __init__(self, creature_id: str, onnx_path: Path, *, require_portable: bool = True):
        self.creature_id = creature_id
        self.onnx_path = Path(onnx_path)
        self.mod = load_creature_contract(creature_id)
        sidecar_path = self.onnx_path.with_suffix(".json")
        if not sidecar_path.is_file():
            raise ValueError(f"policy incompatible: missing sidecar {sidecar_path.name} (R10/R14)")
        self.sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
        problems = self.mod.verify_sidecar(self.sidecar, require_portable=require_portable)
        if problems:
            raise ValueError(f"policy incompatible ({creature_id}): " + "; ".join(problems))
        self.session = ort.InferenceSession(str(self.onnx_path), providers=["CPUExecutionProvider"])
        self.input_name = self.session.get_inputs()[0].name
        self.output_name = self.session.get_outputs()[0].name

    def act(self, obs_131: Sequence[float]) -> np.ndarray:
        inp = np.asarray(obs_131, dtype=np.float32).reshape(1, -1)
        out = self.session.run([self.output_name], {self.input_name: inp})[0]
        return out[0]


def _build_portable_host_xml(creature_id: str, world: dict, slope_deg: float = 0.0) -> str:
    """R2/R3 portable mount snippet: radian compiler + include creature.xml + Earth floor."""
    creature_xml = (UNITE_ROOT / "creatures" / creature_id / "creature.xml").resolve()
    if not creature_xml.is_file():
        raise FileNotFoundError(f"UNITE creature XML not found: {creature_xml}")
    g = float(world["gravity"][2])  # -9.81
    rad = math.radians(slope_deg)
    gx = -g * math.sin(rad)
    gz = g * math.cos(rad)
    c = world["contact"]
    fric = " ".join(str(x) for x in c["friction"])
    solref = " ".join(str(x) for x in c["solref"])
    solimp = " ".join(str(x) for x in c["solimp"])
    return (
        f'<mujoco model="poolympic_{creature_id}">\n'
        f'  <compiler angle="radian" autolimits="true"/>\n'
        f'  <option timestep="{world["timestep"]}" integrator="implicitfast" '
        f'gravity="{gx:.6f} 0 {gz:.6f}" cone="{c["cone"]}" iterations="10" ls_iterations="20"/>\n'
        f'  <include file="{creature_xml.as_posix()}"/>\n'
        f'  <worldbody>\n'
        f'    <geom name="floor" type="plane" size="0 0 0.05" condim="{c["condim"]}" '
        f'friction="{fric}" solref="{solref}" solimp="{solimp}"/>\n'
        f'  </worldbody>\n'
        f'</mujoco>\n'
    )


def _quat_yaw(quat_wxyz: np.ndarray) -> float:
    w, x, y, z = [float(v) for v in quat_wxyz]
    return math.atan2(2.0 * (w * z + x * y), 1.0 - 2.0 * (y * y + z * z))


def simulate_lane(
    spec: EventSpec,
    lane_index: int,
    creature_id: str,
    *,
    policy: UnitePolicy | None = None,
    allow_zero_action: bool = False,
    duration_override_s: float | None = None,
    seed: int = 0,
    record_replay: bool = False,
) -> tuple[LaneResult, list[dict] | None]:
    """Run one lane of an event in MuJoCo 4.1.0 at 50 Hz (control_dt=0.02, decimation=4)."""
    if creature_id == BYE or not creature_id:
        return LaneResult(lane=lane_index, creature_id=BYE, finished=False, disqualified=False, fell=False, metric=0.0), None

    if policy is None and not allow_zero_action:
        raise ValueError("Refusing to simulate without a verified UNITE policy (pass policy or explicit allow_zero_action)")

    world = json.loads(WORLD_JSON.read_text(encoding="utf-8"))
    mod = load_creature_contract(creature_id)
    rng = np.random.default_rng(seed + lane_index * 997 + spec.number * 31)

    # Load creature scene.xml directly (preserving R2 mesh resolution) and apply world.json Earth overrides (R15)
    scene_xml = UNITE_ROOT / "creatures" / creature_id / "scene.xml"
    model = mujoco.MjModel.from_xml_path(str(scene_xml))
    data = mujoco.MjData(model)

    # Apply world.json Earth parameters (R15, R18, R19)
    g = float(world["gravity"][2])
    rad = math.radians(spec.slope_deg)
    model.opt.timestep = float(world["timestep"])
    model.opt.gravity[:] = (-g * math.sin(rad), 0.0, g * math.cos(rad))
    floor_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "floor")
    if floor_id >= 0:
        model.geom_condim[floor_id] = int(world["contact"]["condim"])
        model.geom_friction[floor_id, :] = world["contact"]["friction"]

    # Map joint & actuator indices by name (never assume raw order, R6)
    jnt_qadr: dict[str, int] = {}
    jnt_vadr: dict[str, int] = {}
    for i in range(model.njnt):
        name = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_JOINT, i)
        if name:
            jnt_qadr[name] = int(model.jnt_qposadr[i])
            jnt_vadr[name] = int(model.jnt_dofadr[i])

    act_for_jnt: dict[str, int] = {}
    for a in range(model.nu):
        jid = int(model.actuator_trnid[a, 0])
        jname = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_JOINT, jid)
        if jname:
            act_for_jnt[jname] = a

    # Reset to home keyframe + small standard reset noise (R36)
    if model.nkey > 0:
        mujoco.mj_resetDataKeyframe(model, data, 0)
    else:
        mujoco.mj_resetData(model, data)
    home_z = float(data.qpos[2])
    if spec.start_supine:
        # E27 Resurrection Dash: start flat on back
        data.qpos[2] = max(0.18, home_z * 0.25)
        data.qpos[3:7] = (0.70710678, 0.0, -0.70710678, 0.0)
    else:
        data.qpos[0] += float(rng.normal(0.0, 0.01))
        data.qpos[1] += float(rng.normal(0.0, 0.01))
    mujoco.mj_forward(model, data)

    start_xy = data.qpos[0:2].copy()
    prev_action = np.zeros(mod.N_ACTION, dtype=np.float32)
    decimation = int(world["decimation"])
    control_dt = float(world["control_dt"])
    max_s = duration_override_s if duration_override_s is not None else spec.max_duration_s
    n_ticks = max(1, round(max_s / control_dt))

    fell = False
    dq = False
    finished = False
    finish_s = max_s
    survival_s = 0.0
    peak_speed = 0.0
    ground_time_s = 0.0
    recovery_drift_s = 0.0
    accum_yaw = 0.0
    prev_yaw = _quat_yaw(data.qpos[3:7])
    progress_m = 0.0

    replay_frames: list[dict] | None = [] if record_replay else None
    body_names = [mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_BODY, b) or f"b{b}" for b in range(1, model.nbody)]

    for tick in range(n_ticks):
        t = tick * control_dt

        # Dynamic event command profile (kept within real-Earth locomotion command space)
        cx, cy, cz = spec.command_xyz
        if spec.number == 11:
            # Mirror slalom weave alternating by lane parity
            sign = 1.0 if (lane_index % 2 == 0) else -1.0
            cy = sign * 0.25 * math.sin(2.0 * math.pi * t / 3.0)
            cz = sign * 0.35 * math.cos(2.0 * math.pi * t / 3.0)
        cmd = (cx, cy, cz)

        # Lateral gust disturbance for E01 & E05 (within R37 push envelope <= 0.8 m/s)
        if spec.gust_mps > 0.0 and tick > 0 and tick % round(4.0 / control_dt) == 0:
            ang = float(rng.uniform(0.0, 2.0 * math.pi))
            data.qvel[0] += spec.gust_mps * 0.5 * math.cos(ang)
            data.qvel[1] += spec.gust_mps * 0.5 * math.sin(ang)

        joint_pos = {jn: float(data.qpos[adr]) for jn, adr in jnt_qadr.items()}
        joint_vel = {jn: float(data.qvel[adr]) for jn, adr in jnt_vadr.items()}
        obs = mod.build_obs(
            joint_pos=joint_pos,
            joint_vel=joint_vel,
            pelvis_quat=data.qpos[3:7],
            pelvis_angvel=data.qvel[3:6],
            prev_action=prev_action,
            command=cmd,
            gait_phase=(t % 1.0),
        )

        if policy is not None:
            raw_act = policy.act(obs)
        else:
            raw_act = np.zeros(mod.N_ACTION, dtype=np.float32)

        targets = mod.map_action(raw_act)
        for jn, target_q in targets.items():
            a_idx = act_for_jnt.get(jn)
            if a_idx is not None:
                data.ctrl[a_idx] = target_q
        prev_action = np.asarray(raw_act, dtype=np.float32)

        for _ in range(decimation):
            mujoco.mj_step(model, data)

        if replay_frames is not None and tick % 2 == 0:  # 25 Hz compact replay
            replay_frames.append(
                {
                    "t": round(t + control_dt, 3),
                    "xpos": [[round(float(v), 4) for v in data.xpos[b]] for b in range(1, model.nbody)],
                    "xquat": [[round(float(v), 4) for v in data.xquat[b]] for b in range(1, model.nbody)],
                }
            )

        # Evaluate physical state
        cur_z = float(data.qpos[2])
        _, _, gz_proj = mod.projected_gravity(data.qpos[3:7])
        upright = abs(gz_proj) >= 0.3 and cur_z >= 0.55 * home_z
        vx, vy = float(data.qvel[0]), float(data.qvel[1])
        spd = math.hypot(vx, vy)
        peak_speed = max(peak_speed, spd)

        dx = float(data.qpos[0] - start_xy[0])
        dy = float(data.qpos[1] - start_xy[1])
        if spec.number == 9:
            progress_m = max(progress_m, -dx)
        elif spec.number == 10:
            progress_m = max(progress_m, abs(dy))
        else:
            progress_m = max(progress_m, dx)

        # Yaw accumulation (E12)
        cur_yaw = _quat_yaw(data.qpos[3:7])
        dyaw = math.atan2(math.sin(cur_yaw - prev_yaw), math.cos(cur_yaw - prev_yaw))
        accum_yaw += abs(dyaw)
        prev_yaw = cur_yaw

        if data.ncon > 0:
            ground_time_s += control_dt
        if math.hypot(dx, dy) > 0.35:
            recovery_drift_s += control_dt

        if upright:
            survival_s = t + control_dt
        elif not spec.start_supine and spec.number != 8:
            fell = True
            if spec.number in (1, 9):
                if spec.number == 9:
                    dq = True
                break

        # Event-specific finish checks
        if spec.distance_m > 0.0 and progress_m >= spec.distance_m:
            finished = True
            finish_s = t + control_dt
            break
        if spec.target_turns > 0.0 and accum_yaw >= spec.target_turns * 2.0 * math.pi:
            finished = True
            finish_s = t + control_dt
            break

    # Compute event metric
    if spec.number == 1:
        finished = not fell
        metric = survival_s
    elif spec.number == 5:
        finished = not fell
        metric = recovery_drift_s
    elif spec.number == 13:
        metric = ground_time_s if finished else max_s
    elif spec.number == 19:
        finished = not fell
        metric = peak_speed
    else:
        metric = finish_s if finished else max_s

    res = LaneResult(
        lane=lane_index,
        creature_id=creature_id,
        finished=finished,
        disqualified=dq,
        fell=fell,
        metric=round(metric, 4),
        progress_m=round(progress_m, 4),
        survival_s=round(survival_s, 4),
    )
    replay = {"creature": creature_id, "bodies": body_names, "frames": replay_frames} if replay_frames is not None else None
    return res, replay


def run_heat(
    event_key: int | str,
    entrants: Sequence[str],
    *,
    policies: dict[str, UnitePolicy] | None = None,
    allow_zero_action: bool = False,
    duration_override_s: float | None = None,
    seed: int = 0,
    record_replay: bool = False,
) -> tuple[HeatOutcome, dict | None]:
    """Run all 8 lanes of one event and return ranked HeatOutcome + optional web replay bundle."""
    if len(entrants) != ENTRANT_COUNT:
        raise ValueError(f"Expected {ENTRANT_COUNT} entrants, got {len(entrants)}")
    spec = get_event_spec(event_key)
    lane_results: list[LaneResult] = []
    lane_replays: list[dict | None] = []
    for lane_idx, cid in enumerate(entrants):
        pol = (policies or {}).get(cid)
        lr, rep = simulate_lane(
            spec,
            lane_idx,
            cid,
            policy=pol,
            allow_zero_action=allow_zero_action,
            duration_override_s=duration_override_s,
            seed=seed,
            record_replay=record_replay,
        )
        lane_results.append(lr)
        lane_replays.append(rep)

    outcome = rank_heat(spec, lane_results)
    replay_bundle = (
        {
            "event_number": spec.number,
            "event_slug": spec.slug,
            "event_name": spec.name,
            "entrants": list(entrants),
            "lanes": lane_replays,
            "standings": [
                {"place": r.place, "lane": r.lane, "label": r.label, "creature_id": r.creature_id, "metric": r.metric, "points": r.points}
                for r in outcome.results
            ],
        }
        if record_replay
        else None
    )
    return outcome, replay_bundle
