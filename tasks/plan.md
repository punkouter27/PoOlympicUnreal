# Vertical-Slice Execution Plan — `PoOlympicUnreal`

Each slice ships vertically with explicit **Acceptance Criteria**, **Test Assertions**, **Verification Steps**, and **Blast Radius**.

| Slice | Goal | Primary Verification Gate |
|---|---|---|
| **Slice 0** | Repo scaffold, `matt` UNITE import, 5-creature adoption (`contracts.lock.json` + Py/C++/JS loaders), `world.json`, legacy art/audio migration | `check_creatures.py`, `validate.py`, `role_obs.py --verify`, `adopt_creature.py --check`, `check_training.py world`, `pytest` |
| **Slice 1** | Train & verify `unitree_r1_a5` via UNITE (`unite_train.py`, 10-corner `unite_eval.py`, `verify_policy.py --check --write --require-card`, `benchmark.ps1`, `role_agent.py --hardware`, `brains.py`) | Sidecar + Card + 10/10 corners + bus check + `pytest tests/test_r1_policy.py` |
| **Slice 2** | Train & verify remaining 4 athletes (`kim`, `grandma`, `zombie`, `matt`) via UNITE and register all 5 in `agents/registry.json` | `verify_policy.py` + `check_training.py card` + `pytest tests/test_all_athletes.py` |
| **Slice 3** | Headless Blender upgraded Stadium + Event Props pipeline (`tools/blender/`) with 88 validated `E##_L0..L7` anchors | Headless Blender exit 0 + `pytest tests/test_blender_assets.py` |
| **Slice 4** | Python/MuJoCo 4.1.0 reference competition engine (`tools/olympicsim/`) for all 11 events, `MeetSeries`, `AgentElo`, Top-5 records, Watchdog, replay export | `pytest tests/test_events_11.py tests/test_elo_and_series.py` |
| **Slice 5** | UE 5.8 project + URLab (MuJoCo 4.1.0) + NNE CPU + 3-mesh humanoid pipeline (R29–R34) + E01 vertical proof | UBT Win64 build + UE Automation tests (`TransformRoundTrip`, `ProxyParity5s`, `NoChaos`, `SidecarRefusal`) |
| **Slice 6** | All 11 UE 5.8 event maps, Main Menu, Podium, Broadcast Camera Director, Instant Replay, Lumen/Niagara VFX, MetaSounds + 5-emotion voice synth | `scripts/verify_all.ps1 -Unreal` + UE Automation suite |
| **Slice 7** | Mobile Unreal (Android scalability/UI/build scripts), Static Web Showcase (`web/` + `/viewer` + `/diag` + 30s Demo), Legacy `PoOlympic` Retirement Audit (`docs/legacy_migration.md`) | `web/build.py`, `test_web_*.py`, `test_legacy_completeness.py`, `scripts/verify_all.ps1` |
