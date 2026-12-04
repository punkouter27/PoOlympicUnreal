"""Render annotated Blender 5.2.3 showcase stills + 360 turntable frames for PoOlympicUnreal.

Runs on CPU (0 MB GPU VRAM) so it never competes with Warp GPU training.
Usage:
    blender --background --python tools/blender/render_showcase_blender.py
"""
from __future__ import annotations

import math
import os
from pathlib import Path

import bpy
from mathutils import Vector

REPO = Path(__file__).resolve().parents[2]
STADIUM_GLB = REPO / "Content" / "Environments" / "Stadium" / "Stadium_UE5.glb"
PROPS_GLB = REPO / "Content" / "Environments" / "Props" / "EventProps_UE5.glb"
OUT_DIR = REPO / "docs" / "showcase" / "assets"
TURNTABLE_DIR = OUT_DIR / "_turntable_frames"


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def import_assets() -> tuple[Vector, Vector]:
    bpy.ops.import_scene.gltf(filepath=str(STADIUM_GLB))
    if PROPS_GLB.is_file():
        bpy.ops.import_scene.gltf(filepath=str(PROPS_GLB))

    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
    mesh_count = 0
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        mesh_count += 1
        # Frame the stadium bowl/track rather than distant skyline trees or outer dome
        if any(k in obj.name for k in ("Track_Oval", "Stand_Upper", "Stand_Lower", "E01_Pad", "E19")):
            for corner in obj.bound_box:
                w = obj.matrix_world @ Vector(corner)
                mins.x = min(mins.x, w.x)
                mins.y = min(mins.y, w.y)
                mins.z = min(mins.z, w.z)
                maxs.x = max(maxs.x, w.x)
                maxs.y = max(maxs.y, w.y)
                maxs.z = max(maxs.z, w.z)
    if mins.x > 1e8:
        mins = Vector((-120.0, -90.0, 0.0))
        maxs = Vector((120.0, 90.0, 45.0))
    print(f"[SHOWCASE] Imported {mesh_count} meshes; bowl bounds min={mins} max={maxs}", flush=True)
    return mins, maxs


def setup_world_and_lights(center: Vector) -> None:
    scene = bpy.context.scene
    world = bpy.data.worlds.new("OlympicSky")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_elevation = math.radians(32.0)
    sky.sun_rotation = math.radians(130.0)
    sky.air_density = 1.1
    bg.inputs["Strength"].default_value = 0.85
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    sun_data = bpy.data.lights.new("SunKey", type="SUN")
    sun_data.energy = 3.5
    sun_data.angle = math.radians(1.5)
    sun = bpy.data.objects.new("SunKey", sun_data)
    scene.collection.objects.link(sun)
    sun.location = (center.x + 40.0, center.y - 40.0, center.z + 60.0)
    sun.rotation_euler = (math.radians(52), math.radians(12), math.radians(40))


def make_camera(name: str, loc: Vector, target: Vector, lens: float = 32.0) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens
    cam_data.clip_start = 0.1
    cam_data.clip_end = 2000.0
    cam = bpy.data.objects.new(name, cam_data)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = loc
    direction = target - loc
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return cam


def configure_cycles_cpu(width: int, height: int, samples: int = 16) -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    scene.view_settings.exposure = -0.35


def configure_workbench(width: int, height: int) -> None:
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.display.shading.shadow_intensity = 0.45
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = 0.0


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    TURNTABLE_DIR.mkdir(parents=True, exist_ok=True)

    clear_scene()
    mins, maxs = import_assets()
    center = (mins + maxs) * 0.5
    size = maxs - mins
    radius = max(size.x, size.y) * 0.5
    setup_world_and_lights(center)

    # 1. Aerial Interior Cutaway Hero Shot (hide Ceiling_Dome for unobstructed bowl view)
    for obj in bpy.context.scene.objects:
        if "Ceiling_Dome" in obj.name or "Roof_" in obj.name:
            obj.hide_render = True
            obj.hide_viewport = True

    configure_cycles_cpu(1280, 720, samples=16)
    bpy.context.scene.view_settings.exposure = -2.35
    cam_aerial = make_camera(
        "CamAerial",
        Vector((center.x - radius * 0.72, center.y - radius * 0.68, mins.z + radius * 0.42)),
        Vector((center.x + 8.0, center.y, mins.z + 1.8)),
        lens=26.0,
    )
    bpy.context.scene.camera = cam_aerial
    bpy.context.scene.render.filepath = str(OUT_DIR / "stadium_aerial_raw.png")
    bpy.ops.render.render(write_still=True)
    print("[SHOWCASE] Rendered stadium_aerial_raw.png", flush=True)
    if "--aerial-only" in os.sys.argv:
        return
    bpy.context.scene.view_settings.exposure = -0.35

    # 2. Trackside & Props Broadcast Angle (restore roof & lighting trusses for authentic indoor shot)
    for obj in bpy.context.scene.objects:
        if "Ceiling_Dome" in obj.name or "Roof_" in obj.name:
            obj.hide_render = False
            obj.hide_viewport = False

    cam_track = make_camera(
        "CamTrack",
        Vector((center.x - radius * 0.42, center.y - radius * 0.14, mins.z + 4.8)),
        Vector((center.x + radius * 0.25, center.y + radius * 0.02, mins.z + 1.4)),
        lens=34.0,
    )
    bpy.context.scene.camera = cam_track
    bpy.context.scene.render.filepath = str(OUT_DIR / "stadium_track_raw.png")
    bpy.ops.render.render(write_still=True)
    print("[SHOWCASE] Rendered stadium_track_raw.png", flush=True)

    # 3. 36-frame smooth 360 interior bowl turntable (hide dome roof so all 11 event pads shine!)
    for obj in bpy.context.scene.objects:
        if "Ceiling_Dome" in obj.name or "Roof_" in obj.name:
            obj.hide_render = True
            obj.hide_viewport = True

    configure_workbench(720, 405)
    cam_orbit = make_camera(
        "CamOrbit",
        Vector((center.x, center.y - radius * 0.85, mins.z + radius * 0.42)),
        Vector((center.x, center.y, mins.z + 1.5)),
        lens=28.0,
    )
    bpy.context.scene.camera = cam_orbit
    n_frames = 36
    for i in range(n_frames):
        ang = (2.0 * math.pi * i) / n_frames + math.radians(225.0)
        loc = Vector((
            center.x + math.cos(ang) * radius * 0.80,
            center.y + math.sin(ang) * radius * 0.80,
            mins.z + radius * 0.38,
        ))
        cam_orbit.location = loc
        cam_orbit.rotation_euler = (Vector((center.x, center.y, mins.z + 1.5)) - loc).to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.render.filepath = str(TURNTABLE_DIR / f"frame_{i:03d}.png")
        bpy.ops.render.render(write_still=True)
    print(f"[SHOWCASE] Rendered {n_frames} turntable frames", flush=True)


if __name__ == "__main__":
    main()
