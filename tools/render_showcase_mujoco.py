"""Generate annotated MuJoCo 4.1.0 animated GIFs + annotated Blender still overlays for PoOlympicUnreal showcase.

Run with:
    uv run --python 3.12 --with "mujoco==4.1.0" --with pillow --with onnxruntime --with numpy tools/render_showcase_mujoco.py
"""
from __future__ import annotations

import importlib.util
import math
from pathlib import Path

import mujoco
import numpy as np
import onnxruntime as ort
from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[1]
UNITE_REPO = REPO.parent / "PoPunkouterSoftware"
CREATURES_DIR = UNITE_REPO / "docs" / "unite" / "creatures"
RUNS_DIR = UNITE_REPO / "docs" / "unite" / "behaviour_runs"
OUT_DIR = REPO / "docs" / "showcase" / "assets"
TURNTABLE_DIR = OUT_DIR / "_turntable_frames"


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/consolab.ttf" if bold else "C:/Windows/Fonts/consola.ttf",
    ]
    for p in candidates:
        if Path(p).is_file():
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                pass
    return ImageFont.load_default()


FONT_SM = load_font(13)
FONT_MD = load_font(16, bold=True)
FONT_LG = load_font(22, bold=True)
FONT_MONO = load_font(13, bold=True)


def load_unite_contract(creature_id: str):
    path = REPO / "unite" / f"{creature_id}.gen.py"
    spec = importlib.util.spec_from_file_location(f"unite_{creature_id}", path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


def pick_r1_onnx() -> tuple[Path, str]:
    bundled_dir = REPO / "unite" / "brains"
    for name in ("r1_walk_v12_portable", "r1_stand_v5_portable"):
        p = bundled_dir / name / "policy.onnx"
        if p.is_file():
            return p, name
    for run in ("r1_walk_v12_portable", "r1_stand_v5_portable"):
        p = RUNS_DIR / run / "policy.onnx"
        if p.is_file():
            return p, run
    fallback = bundled_dir / "r1_walk_v12_portable" / "policy.onnx"
    return fallback, "r1_walk_v12_portable"


def draw_badge(draw: ImageDraw.ImageDraw, xy: tuple[int, int], text: str,
               bg=(12, 18, 30, 220), border=(56, 189, 248, 255), fg=(241, 245, 249, 255),
               font=FONT_MD, pad_x: int = 10, pad_y: int = 5) -> tuple[int, int, int, int]:
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x, y = xy
    rect = (x, y, x + tw + 2 * pad_x, y + th + 2 * pad_y)
    draw.rounded_rectangle(rect, radius=7, fill=bg, outline=border, width=2)
    draw.text((x + pad_x, y + pad_y - 1), text, font=font, fill=fg)
    return rect


def draw_callout(draw: ImageDraw.ImageDraw, box_xy: tuple[int, int], target_xy: tuple[int, int],
                 title: str, subtitle: str = "", accent=(56, 189, 248, 255)) -> None:
    x, y = box_xy
    b1 = draw.textbbox((0, 0), title, font=FONT_MD)
    b2 = draw.textbbox((0, 0), subtitle, font=FONT_SM) if subtitle else (0, 0, 0, 0)
    w = max(b1[2] - b1[0], b2[2] - b2[0]) + 22
    h = (b1[3] - b1[1]) + (b2[3] - b2[1] + 5 if subtitle else 0) + 16
    rect = (x, y, x + w, y + h)

    # Leader line from nearest edge center to target
    cx = min(max(target_xy[0], rect[0]), rect[2])
    cy = min(max(target_xy[1], rect[1]), rect[3])
    draw.line([(cx, cy), target_xy], fill=accent, width=3)
    tx, ty = target_xy
    draw.ellipse((tx - 6, ty - 6, tx + 6, ty + 6), fill=accent, outline=(10, 15, 26, 255), width=2)

    draw.rounded_rectangle(rect, radius=8, fill=(10, 16, 28, 225), outline=accent, width=2)
    draw.text((x + 11, y + 7), title, font=FONT_MD, fill=(248, 250, 252, 255))
    if subtitle:
        draw.text((x + 11, y + 7 + (b1[3] - b1[1]) + 4), subtitle, font=FONT_SM, fill=(186, 230, 253, 255))


def step_policy_episode(creature_id: str, onnx_path: Path, cmd: tuple[float, float, float],
                        seconds: float = 4.8, push_at_steps: list[tuple[int, tuple[float, float]]] | None = None,
                        cam_distance: float = 2.6, cam_elevation: float = -16.0, cam_azimuth: float = 135.0,
                        title: str = "", subtitle: str = "", width: int = 640, height: int = 400) -> list[Image.Image]:
    scene_xml = CREATURES_DIR / creature_id / "scene.xml"
    m = mujoco.MjModel.from_xml_path(str(scene_xml))
    d = mujoco.MjData(m)
    contract = load_unite_contract(creature_id)

    # Reset to keyframe 0 (stand) if present
    if m.nkey > 0:
        mujoco.mj_resetDataKeyframe(m, d, 0)
    else:
        mujoco.mj_resetData(m, d)
    mujoco.mj_forward(m, d)

    sess = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
    in_name = sess.get_inputs()[0].name
    out_name = sess.get_outputs()[0].name

    dt_ctrl = float(contract.CONTROL_DT)  # 0.02s = 50 Hz
    substeps = int(contract.DECIMATION)
    total_ticks = round(seconds / dt_ctrl)
    frame_stride = 3  # 50 / 3 ≈ 16.7 fps

    # Map joint & actuator indices by name (identical to arena.py & unite_eval.py)
    jnt_qadr: dict[str, int] = {}
    jnt_vadr: dict[str, int] = {}
    for jn in contract.ROLE_JOINT_NAMES:
        if not jn:
            continue
        jid = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, jn)
        if jid >= 0:
            jnt_qadr[jn] = int(m.jnt_qposadr[jid])
            jnt_vadr[jn] = int(m.jnt_dofadr[jid])

    act_for_jnt: dict[str, int] = {}
    for a in range(m.nu):
        jid = int(m.actuator_trnid[a, 0])
        if jid >= 0:
            jn = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, jid)
            if jn:
                act_for_jnt[jn] = a

    prev_action = np.zeros(contract.N_ACTION, dtype=np.float32)
    gait_phase = 0.0
    push_map = {step: vec for step, vec in (push_at_steps or [])}

    root_body_id = 1 if m.nbody > 1 else 0
    renderer = mujoco.Renderer(m, height=height, width=width)
    cam = mujoco.MjvCamera()
    cam.type = mujoco.mjtCamera.mjCAMERA_TRACKING
    cam.trackbodyid = root_body_id
    cam.distance = cam_distance
    cam.elevation = cam_elevation
    cam.azimuth = cam_azimuth

    frames: list[Image.Image] = []
    push_flash_until = -1
    last_push_str = ""

    for tick in range(total_ticks):
        if tick in push_map:
            px, py = push_map[tick]
            d.qvel[0] += px
            d.qvel[1] += py
            push_flash_until = tick + 25
            last_push_str = f"GUST IMPULSE ({px:+.2f}, {py:+.2f}) m/s"

        jp = {jn: float(d.qpos[adr]) for jn, adr in jnt_qadr.items()}
        jv = {jn: float(d.qvel[adr]) for jn, adr in jnt_vadr.items()}
        quat = d.qpos[3:7].copy() if m.nq >= 7 else np.array([1.0, 0.0, 0.0, 0.0])
        angvel = d.qvel[3:6].copy() if m.nv >= 6 else np.zeros(3)

        obs = np.asarray(
            contract.build_obs(
                joint_pos=jp,
                joint_vel=jv,
                pelvis_quat=quat,
                pelvis_angvel=angvel,
                prev_action=prev_action,
                command=cmd,
                gait_phase=gait_phase,
            ),
            dtype=np.float32,
        )
        raw_act = sess.run([out_name], {in_name: obs[None, :]})[0].reshape(-1).astype(np.float32)
        targets = contract.map_action(raw_act)
        for jn, q_star in targets.items():
            ai = act_for_jnt.get(jn)
            if ai is not None:
                d.ctrl[ai] = q_star
        prev_action = raw_act.copy()

        for _ in range(substeps):
            mujoco.mj_step(m, d)
        gait_phase = (gait_phase + dt_ctrl / 0.8) % 1.0

        # Compute body-frame forward velocity for HUD
        rot = np.zeros(9, dtype=np.float64)
        mujoco.mju_quat2Mat(rot, quat)
        lin_vel_body = (rot.reshape(3, 3).T @ d.qvel[0:3]).astype(np.float32) if m.nv >= 3 else np.zeros(3)

        if tick % frame_stride == 0:
            cam.azimuth = cam_azimuth + 12.0 * math.sin(tick * 0.03)
            renderer.update_scene(d, camera=cam)
            rgb = renderer.render()
            img = Image.fromarray(rgb).convert("RGBA")
            ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
            dr = ImageDraw.Draw(ov)

            # Top broadcast header strip
            dr.rectangle((0, 0, width, 44), fill=(9, 14, 24, 215))
            dr.line([(0, 44), (width, 44)], fill=(56, 189, 248, 220), width=2)
            dr.text((12, 6), title, font=FONT_MD, fill=(248, 250, 252, 255))
            dr.text((12, 25), subtitle, font=FONT_SM, fill=(148, 163, 184, 255))

            # Right live telemetry badge
            t_sec = tick * dt_ctrl
            vx_now = float(lin_vel_body[0])
            z_now = float(d.qpos[2])
            dr.text((width - 145, 7), f"T = {t_sec:4.2f}s  50Hz", font=FONT_MONO, fill=(56, 189, 248, 255))
            dr.text((width - 145, 24), f"vx={vx_now:+.2f}  z={z_now:.2f}m", font=FONT_MONO, fill=(74, 222, 128, 255))

            if tick <= push_flash_until:
                draw_badge(
                    dr, (14, 54), f"[!] {last_push_str}",
                    bg=(127, 29, 29, 230), border=(248, 113, 113, 255), fg=(254, 226, 226, 255), font=FONT_MD,
                )

            # Bottom telemetry strip
            dr.rectangle((0, height - 30, width, height), fill=(9, 14, 24, 205))
            dist_x = float(d.qpos[0])
            dr.text(
                (12, height - 23),
                f"MuJoCo 4.1.0  |  UNITE v3.1 (baa53c0e)  |  cmd=({cmd[0]:.2f},{cmd[1]:.2f},{cmd[2]:.2f})  |  dist={dist_x:+.2f}m",
                font=FONT_SM, fill=(203, 213, 225, 255),
            )

            img = Image.alpha_composite(img, ov).convert("RGB")
            frames.append(img)

    renderer.close()
    return frames


def render_five_athletes_roster_gif() -> None:
    roster = [
        ("unitree_r1_a5", "Unitree R1 (Flagship)", "26 DoF • 25 kg • 1.21m"),
        ("matt", "Matt (Avaturn GLB)", "28/28 UNITE Roles • Migrated"),
        ("kim", "Kim", "28/28 UNITE Roles • 4.1.0"),
        ("grandma", "Grandma", "28/28 UNITE Roles • 4.1.0"),
        ("zombie", "Zombie", "28/28 UNITE Roles • 4.1.0"),
    ]
    pw, ph = 256, 240
    n_frames = 36
    models_data = []
    for cid, label, meta in roster:
        m = mujoco.MjModel.from_xml_path(str(CREATURES_DIR / cid / "scene.xml"))
        d = mujoco.MjData(m)
        if m.nkey > 0:
            mujoco.mj_resetDataKeyframe(m, d, 0)
        mujoco.mj_forward(m, d)
        r = mujoco.Renderer(m, height=ph, width=pw)
        models_data.append((cid, label, meta, m, d, r))

    canvas_w = pw * 5
    canvas_h = ph + 56
    frames: list[Image.Image] = []

    for fi in range(n_frames):
        ang = (360.0 * fi) / n_frames + 120.0
        canvas = Image.new("RGBA", (canvas_w, canvas_h), (10, 15, 26, 255))
        dr = ImageDraw.Draw(canvas)
        dr.rectangle((0, 0, canvas_w, 56), fill=(15, 23, 42, 255))
        dr.text((18, 8), "UNITE v3.1 Launch Roster — 5 Shared-Contract Humanoid Athletes (interface baa53c0e2ab34bc8)",
                font=FONT_LG, fill=(248, 250, 252, 255))
        dr.text((18, 34), "All 5 athletes share identical 28-role obs/action tensors in MuJoCo 4.1.0 • Matt newly imported from legacy PoOlympic Avaturn GLB",
                font=FONT_SM, fill=(148, 163, 184, 255))

        for idx, (cid, label, meta, m, d, r) in enumerate(models_data):
            cam = mujoco.MjvCamera()
            cam.type = mujoco.mjtCamera.mjCAMERA_FREE
            if cid in ("matt", "kim"):
                cam.lookat[:] = [float(d.qpos[0]), float(d.qpos[1]), 0.92]
                cam.distance = 3.25
            elif cid in ("grandma", "zombie"):
                cam.lookat[:] = [float(d.qpos[0]), float(d.qpos[1]), 0.78]
                cam.distance = 2.65
            else:
                cam.lookat[:] = [float(d.qpos[0]), float(d.qpos[1]), 0.65]
                cam.distance = 2.15
            cam.elevation = -14.0
            cam.azimuth = ang
            r.update_scene(d, camera=cam)
            tile = Image.fromarray(r.render()).convert("RGBA")
            tdr = ImageDraw.Draw(tile)
            tdr.rectangle((0, ph - 44, pw, ph), fill=(9, 14, 24, 220))
            accent = (56, 189, 248, 255) if idx == 0 else (250, 204, 21, 255) if idx == 1 else (168, 85, 247, 255)
            tdr.line([(0, ph - 44), (pw, ph - 44)], fill=accent, width=2)
            tdr.text((8, ph - 40), label, font=FONT_MD, fill=(248, 250, 252, 255))
            tdr.text((8, ph - 20), meta, font=FONT_SM, fill=(186, 230, 253, 255))
            canvas.paste(tile, (idx * pw, 56))
            if idx > 0:
                dr.line([(idx * pw, 56), (idx * pw, canvas_h)], fill=(30, 41, 59, 255), width=2)

        frames.append(canvas.convert("RGB"))

    for _, _, _, _, _, r in models_data:
        r.close()

    out_gif = OUT_DIR / "five_athletes_roster.gif"
    frames[0].save(out_gif, save_all=True, append_images=frames[1:], duration=85, loop=0, optimize=True)
    print(f"[SHOWCASE] Saved {out_gif} ({len(frames)} frames)", flush=True)


def annotate_blender_renders() -> None:
    aerial_raw = OUT_DIR / "stadium_aerial_raw.png"
    if aerial_raw.is_file():
        img = Image.open(aerial_raw).convert("RGBA")
        ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
        dr = ImageDraw.Draw(ov)
        w, h = img.size
        dr.rectangle((0, 0, w, 58), fill=(9, 14, 24, 220))
        dr.line([(0, 58), (w, 58)], fill=(56, 189, 248, 255), width=2)
        dr.text((18, 8), "PoOlympicUnreal — Upgraded UE 5.8 Olympic Stadium (Stadium_UE5.glb)", font=FONT_LG, fill=(248, 250, 252, 255))
        dr.text((18, 35), "Built headlessly in Blender 5.2.3 • 1,745 meshes • 23.75 MB GLB • Imported into 13 populated UE 5.8 .umap levels", font=FONT_SM, fill=(148, 163, 184, 255))

        draw_callout(dr, (28, 92), (int(w * 0.45), int(h * 0.52)), "8-Lane Olympic Track", "88 named Lane Anchors (11 events × 8 lanes)", accent=(56, 189, 248, 255))
        draw_callout(dr, (w - 340, 92), (int(w * 0.68), int(h * 0.34)), "Olympic Cauldron & LED Banners", "PBR metallic/roughness + broadcast signage", accent=(250, 204, 21, 255))
        draw_callout(dr, (28, h - 110), (int(w * 0.36), int(h * 0.64)), "Migrated PBR Stadium Textures", "41 PBR textures + 47 WAV audio cues from PoOlympic", accent=(74, 222, 128, 255))
        draw_callout(dr, (w - 405, h - 110), (int(w * 0.56), int(h * 0.56)), "Medal Podium & Event Props", "11 venues + EventProps_UE5.glb (Ramp, Slalom, Turntable)", accent=(192, 132, 252, 255))

        out = Image.alpha_composite(img, ov).convert("RGB")
        out.save(OUT_DIR / "stadium_aerial_annotated.png", quality=92)
        print("[SHOWCASE] Saved stadium_aerial_annotated.png", flush=True)

    track_raw = OUT_DIR / "stadium_track_raw.png"
    if track_raw.is_file():
        img = Image.open(track_raw).convert("RGBA")
        ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
        dr = ImageDraw.Draw(ov)
        w, h = img.size
        dr.rectangle((0, 0, w, 58), fill=(9, 14, 24, 220))
        dr.line([(0, 58), (w, 58)], fill=(250, 204, 21, 255), width=2)
        dr.text((18, 8), "Trackside Broadcast View — 8-Lane Start & Event Props (EventProps_UE5.glb)", font=FONT_LG, fill=(248, 250, 252, 255))
        dr.text((18, 35), "Supports 6 OlympicHeatDirector Broadcast Cameras • 50 Hz MuJoCo URLab + 15s Instant Replay", font=FONT_SM, fill=(148, 163, 184, 255))

        draw_callout(dr, (28, 92), (int(w * 0.48), int(h * 0.66)), "8 Concurrent Competition Lanes", "MuJoCo 4.1.0 URLab (zero Chaos ragdolls)", accent=(56, 189, 248, 255))
        draw_callout(dr, (w - 360, 92), (int(w * 0.64), int(h * 0.48)), "Event Props & 8.0° Alpine Ramp", "Calibrated to UNITE v3.1 R37 real-Earth envelope", accent=(250, 204, 21, 255))

        out = Image.alpha_composite(img, ov).convert("RGB")
        out.save(OUT_DIR / "stadium_track_annotated.png", quality=92)
        print("[SHOWCASE] Saved stadium_track_annotated.png", flush=True)

    if TURNTABLE_DIR.is_dir():
        pngs = sorted(TURNTABLE_DIR.glob("frame_*.png"))
        if pngs:
            gif_frames = []
            for idx, p in enumerate(pngs):
                im = Image.open(p).convert("RGBA")
                ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
                dr = ImageDraw.Draw(ov)
                w, h = im.size
                dr.rectangle((0, 0, w, 38), fill=(9, 14, 24, 215))
                dr.line([(0, 38), (w, 38)], fill=(56, 189, 248, 220), width=2)
                dr.text((12, 8), f"360° Stadium Flyover — Stadium_UE5.glb + EventProps_UE5.glb   ({idx * 10:3d}°)",
                        font=FONT_MD, fill=(248, 250, 252, 255))
                gif_frames.append(Image.alpha_composite(im, ov).convert("RGB"))
            out_gif = OUT_DIR / "stadium_turntable.gif"
            gif_frames[0].save(out_gif, save_all=True, append_images=gif_frames[1:], duration=90, loop=0, optimize=True)
            print(f"[SHOWCASE] Saved {out_gif} ({len(gif_frames)} frames)", flush=True)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    onnx_path, run_name = pick_r1_onnx()
    print(f"[SHOWCASE] Using R1 policy: {onnx_path} ({run_name})", flush=True)

    # 1. R1 Terminal Velocity Sprint GIF
    sprint_frames = step_policy_episode(
        "unitree_r1_a5", onnx_path, cmd=(0.8, 0.0, 0.0), seconds=4.8,
        cam_distance=2.4, cam_elevation=-15.0, cam_azimuth=130.0,
        title="E19 Terminal Velocity Sprint — Unitree R1 (MuJoCo 4.1.0)",
        subtitle=f"Trained UNITE v3.1 ONNX brain ({run_name}) • 9/10 corners 0.0 falls/min",
    )
    out_sprint = OUT_DIR / "r1_sprint_e19.gif"
    sprint_frames[0].save(out_sprint, save_all=True, append_images=sprint_frames[1:], duration=65, loop=0, optimize=True)
    print(f"[SHOWCASE] Saved {out_sprint} ({len(sprint_frames)} frames)", flush=True)

    # 2. R1 Gust Gauntlet / Push Recovery GIF
    push_frames = step_policy_episode(
        "unitree_r1_a5", onnx_path, cmd=(0.35, 0.0, 0.0), seconds=4.8,
        push_at_steps=[(45, (0.45, 0.35)), (120, (-0.40, 0.35)), (185, (0.30, -0.45))],
        cam_distance=2.5, cam_elevation=-18.0, cam_azimuth=145.0,
        title="E05 Gust Gauntlet & Push Recovery — Unitree R1",
        subtitle="Real-time perturbation impulses • 50 Hz ONNX balance recovery",
    )
    out_push = OUT_DIR / "r1_push_recovery.gif"
    push_frames[0].save(out_push, save_all=True, append_images=push_frames[1:], duration=65, loop=0, optimize=True)
    print(f"[SHOWCASE] Saved {out_push} ({len(push_frames)} frames)", flush=True)

    # 3. 5-Athlete UNITE Roster 360 Turntable Mosaic GIF
    render_five_athletes_roster_gif()

    # 4. Annotate Blender Stadium renders & stitch turntable GIF (if present)
    annotate_blender_renders()
    annotate_web_screenshots()
    print("[SHOWCASE] MUJOCO_SHOWCASE_OK", flush=True)


def annotate_web_screenshots() -> None:
    specs = [
        (
            "web_home_raw.png",
            "web_home_annotated.png",
            [
                ((760, 125), (340, 260), "5-Athlete UNITE v3.1 Roster", "Shared 131-obs / 28-act contract (baa53c0e)", (56, 189, 248, 255)),
                ((820, 385), (560, 445), "8-Lane Mixed-Cast Lineup", "Tap any lane to customize or launch all 11 events", (250, 204, 21, 255)),
                ((780, 610), (420, 650), "All 11 Playable Events", "E01..E27 calibrated to real-Earth R37 envelope", (74, 222, 128, 255)),
            ],
        ),
        (
            "web_viewer_raw.png",
            "web_viewer_annotated.png",
            [
                ((42, 118), (475, 360), "Live 3D Three.js skin.glb Cast", "Unitree R1, Matt (Avaturn), Kim, Grandma, Zombie", (56, 189, 248, 255)),
                ((820, 118), (745, 290), "Gold/Silver/Bronze Medal Podium", "8-lane stadium track + 6 broadcast camera modes", (250, 204, 21, 255)),
                ((42, 470), (200, 585), "50 Hz MuJoCo 4.1.0 Replay Engine", "Instant Replay [R], Camera [C], 30s Idle Demo", (74, 222, 128, 255)),
            ],
        ),
        (
            "web_diag_raw.png",
            "web_diag_annotated.png",
            [
                ((760, 148), (420, 192), "R37 Real-Earth Envelope Gate", "WORLD INSIDE ENVELOPE • 8.0° slope cap • 50 Hz", (74, 222, 128, 255)),
                ((760, 390), (540, 355), "Locked Contract Hashes (R14)", "5 creatures locked to baa53c0e2ab34bc8", (56, 189, 248, 255)),
                ((740, 565), (360, 595), "Policy Inventory & Tier Badges", "release vs smoke tiers tracked honestly", (250, 204, 21, 255)),
            ],
        ),
    ]
    for src_name, dst_name, callouts in specs:
        src = OUT_DIR / src_name
        if not src.is_file():
            continue
        img = Image.open(src).convert("RGBA")
        ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
        dr = ImageDraw.Draw(ov)
        for box_xy, target_xy, title, sub, accent in callouts:
            draw_callout(dr, box_xy, target_xy, title, sub, accent=accent)
        Image.alpha_composite(img, ov).convert("RGB").save(OUT_DIR / dst_name, quality=92)
        print(f"[SHOWCASE] Saved {dst_name}", flush=True)


if __name__ == "__main__":
    main()
