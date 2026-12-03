# Technical Specification — `PoOlympicUnreal`

**Status:** Active (Greenfield v1.0)
**PRD:** [`docs/PRD.md`](docs/PRD.md)
**UNITE Standard:** UNITE v3.1 (`contract_version: 3`, MuJoCo `4.1.0`, `training-envelope.json` v3, `RULES.md` R1–R48 / C1–C8)

---

## 1. System Overview & Virtual Boundary

`PoOlympicUnreal` is an Unreal Engine 5.8 + MuJoCo 4.1.0 autonomous athletic stadium showcase running 8-lane heats across 11 stadium events with 5 UNITE humanoid athletes (`unitree_r1_a5`, `kim`, `grandma`, `zombie`, `matt`).

- **Strict Virtual Boundary (R21, R43):** `PoOlympicUnreal` runs strictly in simulation. It never opens a hardware DDS/motor bus or deploys to the physical Unitree R1. Physical R1 calibration, `sim_real_diff`, deploy gating, and staged bring-up live exclusively in `PoRobotTrain`.
- **Three Runtime Surfaces:**
  1. **Desktop Unreal App (Win64):** UE 5.8 + URLab (MuJoCo 4.1.0) + NNE CPU + Lumen/Nanite/Niagara/MetaSounds.
  2. **Mobile Unreal App (Android):** UE 5.8 Android scalability presets, safe-area responsive Slate/UMG UI, touch controls.
  3. **Web App (`web/`):** Static showcase (`/`, `/viewer`, `/diag`) with `onnxruntime-web` + 3D `skin.glb` viewer + 30s idle demo.

## 2. UNITE v3.1 Contract & Governance Compliance

- **Creatures (R1–R5, R26–R28):** Referenced by local path (`../PoPunkouterSoftware/docs/unite/creatures/<id>/`), never copied into this repo. Hash-pinned in `contracts.lock.json` (`lock_version: 2`).
- **Generated Runtimes:** `unite/<id>.gen.{py,h,js}` generated via `adopt_creature.py`; never hand-edited. CI checks drift via `adopt_creature.py --check --out-dir unite`.
- **Universal Interface (R6–R13):** Humanoid `131` observations → `28` actions, `interface_sha256_16 = baa53c0e2ab34bc8`, plain MLP ONNX, zero in-graph normalization.
- **Refusal Contract (R14):** Runtime loaders compare sidecar hashes (`interface_sha256`, `morphology_sha256`, `physics_sha256`, `contract_version`) against `contracts.lock.json` and refuse mismatches with `"policy incompatible"` in logs and HUD/`/diag`.
- **No Unverified ONNX (R22–R23):** Zero legacy Unity ML-Agents policies are migrated. CI fails on any `.onnx` without a valid sidecar and training card.

## 3. World & Physics Authority (`data/world.json`)

- **Authority (R16):** MuJoCo `4.1.0` steps all athletes and arena geoms at `timestep = 0.005 s` (200 Hz), `decimation = 4`, `control_dt = 0.02 s` (50 Hz), `integrator = implicitfast`. Unreal renders and observes only; zero Chaos physics on creatures.
- **Real-Earth Limits (R18–R19, R35, R37):**
  - Gravity `[0, 0, -9.81]` m/s², SI units.
  - Floor friction `[0.6, 1.0]` (inside `[0.4, 1.2]`), contact `condim = 3`, `cone = pyramidal`.
  - Max terrain roughness `0.03 m`, max slope `8.0°` (E14 Alpine Ramp calibrated to `8.0°`), max latency `20.0 ms`.
- **URLab Re-apply Rule (R15):** On MJCF bind in Unreal/URLab, reapply `physics.option`, free-joint damping/armature, and site positions from the contract and assert the physics fingerprint.

## 4. Unreal 5.8 Humanoid Render & Audio Pipeline (R29–R34)

- **Three-Mesh Flow:** MuJoCo `xpos/xquat` (50 Hz) → `SK_<id>_Proxy` (one bone per MuJoCo body, exact world-transform copy, no IK) → `RTG_<id>_to_Mannequin` / `skin.glb` display mesh.
- **Coordinate Conversion (R32):** Single conversion function (`x_ue = 100·x`, `y_ue = -100·y`, `z_ue = 100·z`; quat `(w, x, y, z) -> (w, -x, y, -z)`), covered by round-trip unit test (`≤ 1e-6 m`, `≤ 1e-6 rad`). Fixed-step sim, interpolated render, zero extrapolation.
- **Zero Chaos (R33):** `PHYS_<id>_Query` has `Simulate Physics = false` on every body; Character Movement Component absent or disabled; cosmetic display-only foot IK capped at `2 cm`.
- **NNE Performance (R34):** NNE ONNX Runtime **CPU** backend, pre-allocated input/output tensors, zero per-tick heap allocations.
- **Audio & Voices:** Migrated WAV banks (`Content/Audio/{Announcer,Crowd,Sfx,Ui}/`) spatialized via UE5 MetaSounds + 5-athlete × 5-emotion × 5-level voice system (`data/voices.json`, including `unitree_r1_a5` robotic-synth profile; procedural fallback never marked `exists: true`).

## 5. Centralized UNITE Training, Rewards & Verification (R35–R45)

- **Central Trainer (C4):** All training runs via `../PoPunkouterSoftware/docs/unite/tools/unite_train.py` (GPU `--backend warp` or CPU) under `training-envelope.json` v3:
  - Episodes `10–30 s`, timeout = truncation, fall = `height < 0.55 × home` or `|g_z| < 0.3`, reset noise (`yaw [-π, π]`, `roll/pitch ≤ 0.1 rad`, `joint σ ≤ 0.05 rad`, `base pos σ ≤ 0.02 m`), command resample `4–10 s`.
  - All 10 core reward terms logged as `r_<term>` with fixed signs (`alive +`, `track_lin_vel_xy +`, `track_ang_vel_z +`, `upright +`, `ang_vel_xy -`, `action_l2 -`, `action_rate -`, `torque_l2 -`, `joint_limit -`, `fall -`), task extras prefixed `task_*`.
- **Verification Gates:**
  - `verify_policy.py <onnx> --creature <id> --check --write --require-card` on every `.onnx`.
  - `unite_eval.py <onnx> --creature <id> --episodes 20 --stamp-card` across all 10 envelope corners (≤ 1 fall/min, ≤ 0.25 m/s vel err, ≤ 90% torque, 0 joint-limit hits).
  - `benchmark.ps1` records `steps_per_s` (R42); `run_report.py` generates plain-language report (R45); `brains.py publish` publishes portable brains (R44).

## 6. Competition Engine & 11 Events

- **8-Lane Heats:** 8 entrant slots (`BYE` spawns none; repeated athletes carry unique lane badges).
- **11 Playable Events:** E01 Iron Pedestal, E05 Gust Gauntlet, E08 30m All Fours, E09 Inverted Sprint, E10 Crab Shuffle Relay, E11 Slalom Sprint, E12 360 Turntable, E13 Steeplechase Jog, E14 Alpine Ramp (8°), E19 Terminal Velocity Sprint, E27 Resurrection Dash.
- **Scoring & Persistence:** Series points `[10, 8, 6, 5, 4, 3, 2, 1]`; ELO starts at `1000`, `K = 32 / (distinct_athletes - 1)`, best lane per athlete, no self-play, unrated on early exit/skip; Top-5 World Records per event; 30s Idle Demo Mode; Stall Watchdog.
