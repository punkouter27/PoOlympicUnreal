Read AGENTS.md.

Two things in it are easy to miss and expensive to get wrong:

- **Section "Cross-app agent format".** Every policy uses the UNITE v3.1 131-observation / 28-action role-ordered interface (`interface_sha256_16 = baa53c0e2ab34bc8`), takes its numbers from `unite/<creature>.gen.*` (checked against `contracts.lock.json`), exports a plain MLP with no normalisation in the graph, trains centrally via `../PoPunkouterSoftware/docs/unite/tools/unite_train.py`, and passes `verify_policy.py --check --write --require-card`. Authoritative rules: `../PoPunkouterSoftware/docs/unite/RULES.md`.
- **Legacy policies are never migrated or promoted.** Zero Unity ML-Agents `.onnx` files belong in this repo; any `.onnx` without a valid sidecar fails CI. `PoOlympicUnreal` is 100% virtual and never deploys to physical robot hardware (`PoRobotTrain` owns R43 hardware bring-up).

If a creature has no contract in `../PoPunkouterSoftware/docs/unite/creatures/`, stop and report it. Do not invent one.
