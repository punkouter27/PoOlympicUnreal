# PoOlympicUnreal

Autonomous, physics-driven athletic stadium showcase built on **Unreal Engine 5.8**, **MuJoCo 4.1.0** (URLab), and **UNITE v3.1**. Five virtual humanoid athletes—**Unitree R1**, **Matt**, **Zombie**, **Grandma**, and **Kim**—compete in 8-lane heats across 11 stadium events under realistic Earth physics.

- **Purely Virtual:** All physics runs in MuJoCo 4.1.0; physical Unitree R1 hardware deployment is handled exclusively by `PoRobotTrain` (R21, R43).
- **Centralized UNITE Training:** All brains train centrally in `../PoPunkouterSoftware/docs/unite/tools/` (`unite_train.py`, `unite_eval.py`, `verify_policy.py`) so every portable brain runs unchanged across all Po Unreal apps.
- **Surfaces:** Desktop Unreal (Win64), Mobile Unreal (Android), and Static Web Showcase (`web/`: `/`, `/viewer`, `/diag`).

## Quick Verification

```powershell
# Check UNITE contract lock & generated runtimes (R26)
uv run ..\PoPunkouterSoftware\docs\unite\tools\adopt_creature.py --check --out-dir unite

# Check real-Earth world envelope (R37)
uv run ..\PoPunkouterSoftware\docs\unite\tools\check_training.py world data\world.json

# Run Python test suite & lint
uv run pytest -q
uv run ruff check .

# Run full verification suite
powershell -ExecutionPolicy Bypass -File scripts\verify_all.ps1
```

## Documentation
- [`docs/PRD.md`](docs/PRD.md) — Product Requirements Document
- [`SPEC.md`](SPEC.md) — Technical Specification
- [`tasks/plan.md`](tasks/plan.md) & [`tasks/todo.md`](tasks/todo.md) — Vertical-Slice Plan & Checklist
- [`docs/ROADMAP.md`](docs/ROADMAP.md) — Roadmap
- [`AGENTS.md`](AGENTS.md) — Agent Conventions & UNITE Cross-App Format
