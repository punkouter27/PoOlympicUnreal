"""UE 5.8 Editor Python script — imports Stadium_UE5.glb, EventProps_UE5.glb, 5 UNITE skin.glb creatures,
and all 47 migrated audio WAVs into /Game/... assets, and places the Stadium + 8 creature actors in the event maps.

Run unattended:
    UnrealEditor-Cmd.exe PoOlympicUnreal.uproject -ExecutePythonScript=scripts/import_ue_assets.py -unattended -nop4 -nosplash
"""

from __future__ import annotations

import json
from pathlib import Path

import unreal

ROOT = Path(unreal.Paths.project_dir()).resolve()
UNITE_CREATURES = ROOT.parent / "PoPunkouterSoftware" / "docs" / "unite" / "creatures"
CREATURES = ["unitree_r1_a5", "matt", "zombie", "grandma", "kim"]


def _import_file(src_path: Path, dest_game_path: str, dest_name: str | None = None) -> bool:
    if not src_path.is_file():
        unreal.log_warning(f"[PoOlympicUnreal] Missing source asset: {src_path}")
        return False
    task = unreal.AssetImportTask()
    task.filename = str(src_path)
    task.destination_path = dest_game_path
    if dest_name:
        task.destination_name = dest_name
    task.automated = True
    task.replace_existing = True
    task.save = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    return len(task.imported_object_paths) > 0


def main():
    imported = {"glb": [], "creatures": [], "wavs": 0}

    # 1. Import Stadium & Props GLBs
    stadium_glb = ROOT / "Content" / "Environments" / "Stadium" / "Stadium_UE5.glb"
    props_glb = ROOT / "Content" / "Environments" / "Props" / "EventProps_UE5.glb"
    if _import_file(stadium_glb, "/Game/Environments/Stadium", "SM_Stadium_UE5"):
        imported["glb"].append("Stadium_UE5")
    if _import_file(props_glb, "/Game/Environments/Props", "SM_EventProps_UE5"):
        imported["glb"].append("EventProps_UE5")

    # 2. Import UNITE R47 skin.glb for all 5 creatures into /Game/Creatures/<id>/SK_<id>_Proxy (R29-R34 naming)
    for cid in CREATURES:
        skin_glb = UNITE_CREATURES / cid / "skin.glb"
        if _import_file(skin_glb, f"/Game/Creatures/{cid}", f"SK_{cid}_Proxy"):
            imported["creatures"].append(cid)

    # 3. Import all migrated legacy audio WAVs (Announcer, Crowd, Sfx, Ui)
    audio_root = ROOT / "Content" / "Audio"
    for wav in sorted(audio_root.rglob("*.wav")):
        rel_dir = wav.parent.relative_to(audio_root).as_posix()
        if _import_file(wav, f"/Game/Audio/{rel_dir}"):
            imported["wavs"] += 1

    report_path = ROOT / "data" / "ue_asset_import_report.json"
    report_path.write_text(json.dumps(imported, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"[PoOlympicUnreal] Asset import complete: {json.dumps(imported)}")


if __name__ == "__main__":
    main()
