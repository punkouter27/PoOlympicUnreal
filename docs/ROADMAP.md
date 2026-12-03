# Roadmap — `PoOlympicUnreal`

## Phase 1 — UNITE v3.1 Foundation & Complete Legacy Migration (Slices 0–4)
- **Exit Criteria:**
  - All 5 launch athletes (`unitree_r1_a5`, `kim`, `grandma`, `zombie`, `matt`) verified in `PoPunkouterSoftware/docs/unite/creatures/` and hash-pinned in `contracts.lock.json` (UNITE v3.1, MuJoCo 4.1.0).
  - `data/world.json` verified `WORLD INSIDE ENVELOPE` (`check_training.py world`).
  - Portable UNITE brains trained centrally (`unite_train.py` on real-Earth envelope v3) starting with `unitree_r1_a5`, passing `verify_policy.py --check --write --require-card`, 10-corner `unite_eval.py`, and `benchmark.ps1`.
  - Upgraded stadium and 11-event props built reproducibly via headless Blender.
  - Deterministic headless MuJoCo 4.1.0 reference competition engine covering all 11 playable events, `MeetSeries`, `AgentElo`, Top-5 World Records, and Stall Watchdog.

## Phase 2 — Unreal Engine 5.8 Runtime, Upgraded Audio/Visuals & Multi-Surface Launch (Slices 5–7)
- **Exit Criteria:**
  - UE 5.8 Desktop (Win64) runtime with URLab (MuJoCo 4.1.0), NNE CPU (zero per-tick allocations), and R29–R34 3-mesh humanoid render pipeline (`≤ 1 mm / ≤ 0.5°` proxy parity, zero Chaos).
  - All 11 playable 8-lane stadium event maps, Main Menu, Podium Ceremony, Broadcast Camera Director, Instant Replay, 30s Idle Demo Mode, Lumen/Niagara stadium lighting/VFX, and MetaSounds + 5-emotion voice synth.
  - Mobile Unreal (Android scalability, responsive safe-area UI, touch controls, packaging pipeline).
  - Static Web Showcase (`web/`: `/`, `/viewer`, `/diag`, 30s Demo Mode) with desktop (`1366×768`) and mobile (`390×844`) visual checks.
  - Complete `docs/legacy_migration.md` sign-off confirming legacy `PoOlympic` can be safely deleted.

## Phase 3 — Physical Unitree R1 Hardware Bring-Up (External — `PoRobotTrain`, R43)
- **Owner:** `PoRobotTrain` (out of scope for `PoOlympicUnreal` runtime, which remains 100% virtual).
- **Exit Criteria:** Weigh physical Unitree R1, calibrate twin (`calibrate_sim.py`: RMS ≤ 2°, max ≤ 5°), verify `sim_real_diff` (< 5° across ≥ 500 ticks), pass `deploy.json` gate, and complete staged bring-up (`gantry` → `low_gain` → `supported_floor` → `free`) with `--require-robot-ready`.

## Phase 4 — Post-MVP Expansion
- Add remaining 5 legacy catalog events (E15 Cross-Country Rubble, E16 Platform Drop, E17 Stadium Stair Climb, E20 Low Hurdle Dash, E21 Sandpit Long Jump).
- Add Tier 2 vision-enabled (`eyes v1`, R48) obstacle & arena-brawl modes (Sumo Ring, Narrow Bridge, Shrinking Safe-Zone, Center Beacon, Hilltop Scramble).
- Optional recorded voice packs, cloud leaderboards, and interactive director modes.
