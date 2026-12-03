# Task Checklist — `PoOlympicUnreal`

- [x] **Slice 0.1:** Import `matt` (`PoOlympic/SourceArt/test_MATT_Avaturn.glb`) via `unite_import.py` and verify all 7 UNITE creatures (`check_creatures.py`, `validate.py`, `role_obs.py --verify`)
- [x] **Slice 0.2:** Initialize `PoOlympicUnreal` git repo, directory structure, `contracts.lock.json`, and Py/C++/JS contract loaders via `adopt_creature.py`
- [x] **Slice 0.3:** Migrate reusable legacy Stadium/Props Blender files, textures, Crowd/FX PNGs, 47 audio WAVs, `events_catalog.json`, `venues.json`, `voices.json`, and `test_MATT_Avaturn.glb`
- [x] **Slice 0.4:** Extend `data/voices.json` with `unitree_r1_a5`, copy `docs/PRD.md`, add `tests/test_contract_lock.py`, verify Slice 0 gates + `benchmark.ps1` (`28,792.3 steps/s`)
- [x] **Slice 1:** Train `unitree_r1_a5` via UNITE GPU Warp (`r1_walk_v3_poolympic`, 14.7M env steps, 9/10 eval corners passing, `push` torque/limits fixed, `verify_policy.py --check --write --require-card`, `role_agent.py --hardware`, R45 `run_report.py`)
- [x] **Slice 2:** Run UNITE v3.1 training + `verify_policy.py --check --write --require-card` for `kim`, `grandma`, `zombie`, `matt`; sync all 5 verified brains + `agents/registry.json` + live E01 MuJoCo 4.1.0 replay
- [x] **Slice 3:** Build upgraded `Stadium_UE5.glb` (24.9 MB, 88/88 anchors) & `EventProps_UE5.glb` via headless Blender 5.2.3 LTS
- [x] **Slice 4:** Build Python/MuJoCo 4.1.0 reference engine (`tools/olympicsim/`) for all 11 events, ELO, Series, Records, Watchdog, and replay export
- [x] **Slice 5:** Build UE 5.8 project (`PoOlympicUnreal.uproject`), URLab patch/setup script, NNE CPU runner, 3-mesh humanoid pipeline (R29–R34), and 5 C++ UE Automation Tests
- [x] **Slice 6:** Generate all 13 UE 5.8 maps (`L_MainMenu`, `L_Podium`, 11 playable event maps), Competition Subsystem, Broadcast HUD, Instant Replay, and Audio/Voice Subsystem
- [x] **Slice 7:** Build Android mobile config/preflight, `web/` static showcase (`/`, `/viewer`, `/diag`), `scripts/verify_all.ps1`, and `docs/legacy_migration.md` retirement audit
