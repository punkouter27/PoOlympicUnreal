# Agent guide — PoOlympicUnreal

`PoOlympicUnreal` is an Unreal Engine 5.8 + MuJoCo 4.1.0 + UNITE v3.1 autonomous athletic stadium simulation across Win64 Desktop, Android Mobile, and a static Web showcase (`web/`). MuJoCo is the sole physics authority; Unreal renders and presents the simulation. This repo is **100% virtual** — physical Unitree R1 calibration and hardware bring-up live exclusively in `PoRobotTrain` (R21, R43).

## Read first

- Project design & tracking: `SPEC.md`, `docs/PRD.md`, `docs/ROADMAP.md`, `tasks/plan.md`, `tasks/todo.md`
- Repo map & detailed UNITE rules: `docs/AGENTS_REFERENCE.md`
- Authoritative UNITE framework: `../PoPunkouterSoftware/docs/unite/RULES.md` and `../PoPunkouterSoftware/docs/unite/docs/AGENTS-SECTION.md`

## Core guardrails

- **No local RL training:** All UNITE brains train centrally in `../PoPunkouterSoftware/docs/unite/tools/unite_train.py` and verify via `verify_policy.py --check --write --require-card`. Never author or train UNITE brains inside this repo.
- **One interface (131 obs / 28 actions):** Read contract constants exclusively from generated `unite/<creature>.gen.{py,h,js}` pinned by `contracts.lock.json` (`interface_sha256_16 = baa53c0e2ab34bc8`). Never hand-edit generated files or invent missing creature contracts (R28).
- **Strict verification & refusal:** Load only verified, portable brains (`--verify-sidecar --require-portable`, R14/R41); never migrate legacy Unity ML-Agents `.onnx` files (R22–R23).
- **Unreal render pipeline (R29–R34):** Drive `SK_<id>_Proxy` from MuJoCo transforms, retarget to display meshes, keep Chaos off creatures, cap cosmetic foot IK at 2 cm, and use zero-alloc NNE CPU inference.

## Verification & Agent Rules

- Tests & lint: `uv run ruff check .` and targeted `uv run pytest <changed> -q`
- Static web build: `uv run python web/build.py`; full gate: `scripts/verify_all.ps1` (`-Unreal` for UE 5.8)
- Only run tests related to recently changed functionality — never run ALL tests. Always ask 3 follow-up questions on the work just done. Any answer over 100 words must include a simple TL;DR of 20 words or less.
