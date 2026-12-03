"""Unreal Engine 5.8 Editor Python script — builds all 11 Stadium Event Maps + MainMenu + Podium (Slice 6).

Run unattended via:
    UnrealEditor-Cmd.exe PoOlympicUnreal.uproject -ExecutePythonScript=scripts/build_ue_maps.py -unattended -nop4 -nosplash
"""

from __future__ import annotations

import json
from pathlib import Path

import unreal

ROOT = Path(unreal.Paths.project_dir()).resolve()
VENUES = json.loads((ROOT / "data" / "venues.json").read_text(encoding="utf-8"))
PLAYABLE = [
    (1, "E01_IronPedestal"),
    (5, "E05_GustGauntlet"),
    (8, "E08_30mAllFours"),
    (9, "E09_InvertedSprint"),
    (10, "E10_CrabShuffle"),
    (11, "E11_SlalomSprint"),
    (12, "E12_360Turntable"),
    (13, "E13_SteeplechaseJog"),
    (14, "E14_AlpineRamp"),
    (19, "E19_TerminalVelocity"),
    (27, "E27_ResurrectionDash"),
]


def _mj_to_ue_loc(pos_mj: list[float]) -> unreal.Vector:
    # Single R32 conversion: x*100, -y*100, z*100
    return unreal.Vector(pos_mj[0] * 100.0, -pos_mj[1] * 100.0, pos_mj[2] * 100.0)


def _setup_broadcast_lighting():
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    sun = sub.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 5000), unreal.Rotator(-38, -25, 0))
    sun.set_actor_label("Stadium_SunLight")
    sun.light_component.set_intensity(8.0)

    sky = sub.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 5200))
    sky.set_actor_label("Stadium_SkyLight")
    sky.light_component.set_editor_property("real_time_capture", True)

    atmo = sub.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0))
    atmo.set_actor_label("Stadium_SkyAtmosphere")

    fog = sub.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 0))
    fog.set_actor_label("Stadium_AtmosphereFog")


def _build_map(package_path: str, event_num: int | None = None):
    lvl = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    lvl.new_level(package_path)
    _setup_broadcast_lighting()

    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    cam = sub.spawn_actor_from_class(unreal.CameraActor, unreal.Vector(-900, 0, 380), unreal.Rotator(-18, 0, 0))
    cam.set_actor_label("BroadcastCamera_Main")

    if event_num is not None:
        ev_key = f"{event_num:02d}"
        lanes = VENUES["events"][ev_key]["lanes"]
        for idx, ldata in enumerate(lanes):
            loc = _mj_to_ue_loc(ldata["pos"])
            rot = unreal.Rotator(0.0, -float(ldata["yaw_deg"]), 0.0)
            actor = sub.spawn_actor_from_class(unreal.TargetPoint, loc, rot)
            actor.set_actor_label(f"Anchor_E{event_num:02d}_L{idx}")

    lvl.save_current_level()
    unreal.log(f"[PoOlympicUnreal] Built map {package_path}")


def main():
    _build_map("/Game/Maps/L_MainMenu", None)
    _build_map("/Game/Maps/L_Podium", None)
    for ev_num, map_name in PLAYABLE:
        _build_map(f"/Game/Maps/{map_name}", ev_num)
    unreal.log(f"[PoOlympicUnreal] Built all {len(PLAYABLE) + 2} maps successfully.")


if __name__ == "__main__":
    main()
