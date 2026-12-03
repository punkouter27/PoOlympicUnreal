# Legacy `PoOlympic` → `PoOlympicUnreal` Migration & Retirement Audit

This ledger verifies that every reusable source asset, event specification, audio bank, and character model from the legacy Unity repository (`PoOlympic/`) has been migrated into `PoOlympicUnreal/` or the central UNITE v3.1 registry (`PoPunkouterSoftware/docs/unite/`), enabling safe deletion of `PoOlympic/`.

| Legacy Source (`PoOlympic/`) | Status | Destination & Evidence |
|---|---|---|
| `SourceArt/test_MATT_Avaturn.glb` | **Migrated & Imported** | Onboarded to `PoPunkouterSoftware/docs/unite/creatures/matt/` (28/28 roles, `skin.glb`, `contract.json`, `golden_role_obs.npz`); raw provenance backup kept at `source_art/characters/matt/test_MATT_Avaturn.glb` |
| `SourceArt/Kim/kim.glb`, `Grandma/grandma.glb`, `Zombie/zombie.glb` | **Verified in UNITE** | Already registered as UNITE v3.1 creatures (`kim`, `grandma`, `zombie`) with `skin.glb` and pinned by hash in `contracts.lock.json` |
| Unitree R1 (new flagship) | **Adopted & Trained** | Pinned in `contracts.lock.json` (`unitree_r1_a5`, 26/28 roles, `hardware: true`); trained centrally via `PoPunkouterSoftware/docs/unite/tools/unite_train.py` (`r1_walk_v3_poolympic`, 9/10 corners + ongoing push polish) |
| `SourceArt/Stadium/{stadium.blend, build_*.py, textures/*}` | **Migrated & Upgraded** | Copied to `tools/blender/stadium/` and upgraded via headless Blender 5.2 (`tools/blender/build_ue5_stadium.py`) into `Content/Environments/Stadium/Stadium_UE5.glb` (24.9 MB, 1,745 objects, 88/88 playable event anchors, Medal Podium, LED ribbons, Olympic Cauldron) |
| `SourceArt/Props/{event_props.blend, build_props.py}` | **Migrated & Upgraded** | Copied to `tools/blender/props/` and upgraded into `Content/Environments/Props/EventProps_UE5.glb` (beveled PBR props + Finish Arch + Starting Blocks) |
| `Assets/_Project/Environments/Art/Stadium/{events_catalog.json, venues.json}` | **Migrated** | Copied to `data/events_catalog.json` & `data/venues.json`; mirrored by `tools/olympicsim/rules.py` and `UOlympicCompetitionSubsystem` |
| `Assets/_Project/Environments/Art/Stadium/Crowd/*.png` & `Fx/*.png` | **Migrated** | Copied to `Content/Environments/Crowd/` & `Content/Environments/Fx/` (8 PNG textures) |
| `Assets/_Project/Environments/Audio/{Announcer,Crowd,Sfx,Ui}/*.wav` | **Migrated** | All 47 WAV clips copied to `Content/Audio/{Announcer,Crowd,Sfx,Ui}/` |
| `Assets/_Project/Environments/Audio/Characters/voices.json` | **Migrated & Extended** | Copied to `data/voices.json` and extended with `unitree_r1_a5` (`UNITREE R1`, `timbre: "robotic-synth"`) across 5 emotions × 5 levels × 5 takes |
| Legacy Unity C# Scripts (`MeetSeries`, `AgentElo`, `DemoMode`, `InstantReplay`, 11 Events) | **Recreated Cleanly** | Re-implemented in Python/MuJoCo 4.1.0 (`tools/olympicsim/`), UE 5.8 C++ (`Source/PoOlympicUnreal/`), and Web Showcase (`web/`) |
| Legacy Unity ML-Agents `.onnx` & `Training/` (MuJoCo 3.11) | **Intentionally Retired (R9, R22)** | Unity ML-Agents graphs bake normalization into the graph and violate UNITE v3.1 (R9, R17). Replaced by central UNITE v3.1 training in `PoPunkouterSoftware/docs/unite/tools/` |

## Safe Retirement Checklist
- [x] All 5 launch athletes (`unitree_r1_a5`, `matt`, `zombie`, `grandma`, `kim`) locked in `contracts.lock.json` and verified against UNITE v3.1 goldens (`≤ 1e-5`).
- [x] All 47 audio WAVs, 41 stadium PBR textures, 8 Crowd/FX PNGs, Blender `.blend` + `.py` scripts, `events_catalog.json`, `venues.json`, `voices.json`, and `test_MATT_Avaturn.glb` verified inside `PoOlympicUnreal/`.
- [x] Zero runtime references from `PoOlympicUnreal/` back to `PoOlympic/`.
- [ ] **Manual Owner Step:** After final visual review of `PoOlympicUnreal`, you may delete `c:\Users\punko\Downloads\_CODEMATT\PoOlympic`.
