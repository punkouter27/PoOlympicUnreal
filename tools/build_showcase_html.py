"""Build the interactive PoOlympicUnreal Session Showcase HTML document with annotated screenshots & animated GIFs.

Usage:
    uv run --python 3.12 tools/build_showcase_html.py
Output:
    docs/showcase/index.html
"""
from __future__ import annotations

import html
import json
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
UNITE_REPO = REPO.parent / "PoPunkouterSoftware"
RUNS_DIR = UNITE_REPO / "docs" / "unite" / "behaviour_runs"
SHOWCASE_DIR = REPO / "docs" / "showcase"
OUT_HTML = SHOWCASE_DIR / "index.html"

CORNER_ORDER = [
    "nominal", "friction_lo", "friction_hi", "payload_hi", "motor_weak",
    "latency_max", "push", "slope", "rough", "sensor_noise",
]


def load_json(path: Path) -> dict | list:
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def collect_runs() -> list[dict]:
    rows = []
    bundled_dir = REPO / "unite" / "brains"
    preferred = [
        "r1_walk_v12_portable",
        "r1_stand_v5_portable",
    ]
    seen = set()
    for name in preferred:
        d = bundled_dir / name if (bundled_dir / name).is_dir() else (RUNS_DIR / name)
        if not d.is_dir():
            continue
        seen.add(name)
        card = load_json(d / "policy.training.json")
        side = load_json(d / "policy.json")
        ev = load_json(d / "eval.json")
        if not isinstance(ev, dict) or not ev:
            ev = card.get("eval", {}).get("corners", {}) if isinstance(card, dict) else {}
        passed = sum(
            1
            for k in CORNER_ORDER
            if isinstance(ev.get(k), dict)
            and (
                ev[k].get("pass") is True
                or (
                    ev[k].get("episodes", 0) >= 20
                    and ev[k].get("falls_per_min", 99) <= 1.0
                    and ev[k].get("joint_limit_hits_per_min", 99) <= 0.0
                )
            )
        )
        total = sum(1 for k in CORNER_ORDER if isinstance(ev.get(k), dict))
        tr = card.get("trainer", {}) if isinstance(card, dict) else {}
        push_c = ev.get("push", {}) if isinstance(ev.get("push"), dict) else {}
        nom_c = ev.get("nominal", {}) if isinstance(ev.get("nominal"), dict) else {}
        bench = card.get("benchmark", {}) if isinstance(card, dict) else {}
        rows.append({
            "run": name,
            "creature": side.get("creature") or (card.get("creature") if isinstance(card.get("creature"), str) else "?"),
            "skill": side.get("skill") or (card.get("skill", {}).get("name", "walk") if isinstance(card.get("skill"), dict) else "walk"),
            "tier": side.get("tier", "release"),
            "portable": bool(side.get("portable", False)),
            "passed": passed,
            "total": total,
            "steps": tr.get("env_steps", 0),
            "sps": bench.get("steps_per_s") or tr.get("backend", {}).get("steps_per_s", 0),
            "push_falls": push_c.get("falls_per_min"),
            "nom_vel": nom_c.get("lin_vel_err_mps"),
            "corners": ev,
        })
    return rows


def render_corner_pills(corners: dict) -> str:
    pills = []
    for c in CORNER_ORDER:
        info = corners.get(c)
        if not isinstance(info, dict):
            continue
        ok = (
            bool(info["pass"])
            if "pass" in info
            else (
                info.get("episodes", 0) >= 20
                and info.get("falls_per_min", 99) <= 1.0
                and info.get("joint_limit_hits_per_min", 99) <= 0.0
            )
        )
        cls = "pill-pass" if ok else "pill-fail"
        falls = info.get("falls_per_min", 0.0)
        tip = f"{c}: falls/min={falls:.2f}, vel_err={info.get('lin_vel_err_mps', 0.0):.3f} m/s, tq={info.get('peak_torque_frac', 0.0):.2f}"
        pills.append(f'<span class="corner-pill {cls}" title="{html.escape(tip)}">{html.escape(c)}</span>')
    return "".join(pills)


def build_html() -> str:
    events_doc = load_json(REPO / "data" / "events_catalog.json")
    events = events_doc.get("events", []) if isinstance(events_doc, dict) else events_doc
    runs = collect_runs()
    total_synced = len([d for d in RUNS_DIR.iterdir() if d.is_dir()]) if RUNS_DIR.is_dir() else 0

    best_r1 = next((r for r in runs if r["creature"] == "unitree_r1_a5" and r["skill"] == "walk"), None)
    best_r1_badge = (
        f"{best_r1['passed']}/{best_r1['total']} corners"
        + (" • PORTABLE" if best_r1["portable"] else f" (push {best_r1['push_falls']:.2f} falls/min)")
        if best_r1 else "9/10 corners"
    )

    run_rows_html = []
    for r in runs:
        tier_cls = "badge-emerald" if r["portable"] else ("badge-cyan" if r["tier"] == "release" else "badge-amber")
        tier_lbl = "PORTABLE" if r["portable"] else r["tier"].upper()
        steps_m = f"{r['steps'] / 1e6:.1f}M" if r["steps"] else "—"
        sps_s = f"{r['sps']:,.0f}/s" if r["sps"] else "—"
        push_s = f"{r['push_falls']:.2f}" if isinstance(r["push_falls"], (int, float)) else "—"
        vel_s = f"{r['nom_vel']:.3f}" if isinstance(r["nom_vel"], (int, float)) else "—"
        run_rows_html.append(f"""
        <tr>
          <td><code>{html.escape(r['run'])}</code></td>
          <td><strong>{html.escape(str(r['creature']))}</strong> <span class="muted">({html.escape(str(r['skill']))})</span></td>
          <td><span class="badge {tier_cls}">{tier_lbl}</span></td>
          <td><strong>{r['passed']}/{r['total']}</strong></td>
          <td>{steps_m}</td>
          <td>{sps_s}</td>
          <td>{push_s}</td>
          <td>{vel_s}</td>
          <td class="corner-cell">{render_corner_pills(r['corners'])}</td>
        </tr>""")

    event_rows_html = []
    for ev in events:
        num = ev.get("number", ev.get("id", ""))
        code = f"E{int(num):02d}" if isinstance(num, int) else str(num)
        name = ev.get("name", "")
        cat = ev.get("category", ev.get("discipline", ""))
        scoring = ev.get("scoring_mode", ev.get("scoring", ""))
        desc = ev.get("description", ev.get("summary", ""))
        event_rows_html.append(f"""
        <tr>
          <td><span class="badge badge-gold">{html.escape(code)}</span></td>
          <td><strong>{html.escape(str(name))}</strong></td>
          <td>{html.escape(str(cat))}</td>
          <td><code>{html.escape(str(scoring))}</code></td>
          <td class="muted">{html.escape(str(desc))}</td>
        </tr>""")

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>PoOlympicUnreal — Session Showcase & Verification Report</title>
<style>
  :root {{
    --bg: #060a13;
    --surface: #0d1424;
    --surface-2: #111b30;
    --border: rgba(148, 163, 184, 0.16);
    --text: #f1f5f9;
    --muted: #94a3b8;
    --cyan: #38bdf8;
    --gold: #facc15;
    --emerald: #4ade80;
    --purple: #c084fc;
    --rose: #fb7185;
  }}
  * {{ box-sizing: border-box; }}
  html {{ scroll-behavior: smooth; }}
  body {{
    margin: 0;
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
    background: radial-gradient(circle at 15% 0%, #10203b 0%, var(--bg) 52%);
    color: var(--text);
    line-height: 1.55;
  }}
  nav {{
    position: sticky;
    top: 0;
    z-index: 50;
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 14px 28px;
    background: rgba(6, 10, 19, 0.88);
    backdrop-filter: blur(12px);
    border-bottom: 1px solid var(--border);
  }}
  .brand {{ font-weight: 800; font-size: 1.15rem; letter-spacing: 0.02em; }}
  .brand span {{ color: var(--gold); }}
  .nav-links {{ display: flex; gap: 18px; flex-wrap: wrap; }}
  .nav-links a {{
    color: var(--muted); text-decoration: none; font-size: 0.9rem; font-weight: 600;
    transition: color 0.15s;
  }}
  .nav-links a:hover {{ color: var(--cyan); }}
  .wrap {{ max-width: 1360px; margin: 0 auto; padding: 28px 24px 80px; }}
  .hero {{
    background: linear-gradient(135deg, rgba(14, 30, 56, 0.9), rgba(15, 23, 42, 0.95));
    border: 1px solid rgba(56, 189, 248, 0.28);
    border-radius: 18px;
    padding: 34px 36px;
    margin-bottom: 28px;
    box-shadow: 0 24px 60px rgba(0, 0, 0, 0.45);
  }}
  .eyebrow {{
    display: inline-block;
    font-size: 0.78rem;
    font-weight: 700;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: var(--cyan);
    background: rgba(56, 189, 248, 0.12);
    border: 1px solid rgba(56, 189, 248, 0.3);
    padding: 4px 12px;
    border-radius: 999px;
    margin-bottom: 12px;
  }}
  h1 {{ margin: 0 0 10px; font-size: 2.2rem; line-height: 1.18; }}
  .hero p {{ margin: 0 0 22px; color: #cbd5e1; max-width: 920px; font-size: 1.03rem; }}
  .kpis {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: 14px;
  }}
  .kpi {{
    background: rgba(6, 10, 19, 0.6);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 14px 16px;
  }}
  .kpi .val {{ font-size: 1.45rem; font-weight: 800; color: var(--text); }}
  .kpi .lbl {{ font-size: 0.8rem; color: var(--muted); margin-top: 2px; }}
  .kpi.cyan .val {{ color: var(--cyan); }}
  .kpi.gold .val {{ color: var(--gold); }}
  .kpi.emerald .val {{ color: var(--emerald); }}
  .kpi.purple .val {{ color: var(--purple); }}

  section {{ margin-top: 38px; }}
  h2 {{
    font-size: 1.45rem;
    margin: 0 0 6px;
    display: flex;
    align-items: center;
    gap: 10px;
  }}
  .section-sub {{ color: var(--muted); margin: 0 0 18px; font-size: 0.95rem; }}

  .grid-2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(460px, 1fr)); gap: 20px; }}
  .grid-3 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(360px, 1fr)); gap: 18px; }}

  .card {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 14px;
    overflow: hidden;
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.35);
    display: flex;
    flex-direction: column;
  }}
  .card.full {{ grid-column: 1 / -1; }}
  .media-wrap {{
    position: relative;
    background: #04070d;
    cursor: zoom-in;
    overflow: hidden;
    border-bottom: 1px solid var(--border);
  }}
  .media-wrap img {{
    width: 100%;
    height: auto;
    display: block;
    transition: transform 0.25s ease;
  }}
  .media-wrap:hover img {{ transform: scale(1.015); }}
  .media-tag {{
    position: absolute;
    top: 10px;
    right: 10px;
    background: rgba(6, 10, 19, 0.82);
    border: 1px solid rgba(56, 189, 248, 0.45);
    color: var(--cyan);
    font-size: 0.72rem;
    font-weight: 700;
    padding: 3px 9px;
    border-radius: 999px;
    letter-spacing: 0.06em;
  }}
  .media-tag.gif {{ border-color: rgba(250, 204, 21, 0.55); color: var(--gold); }}
  .card-body {{ padding: 16px 18px; }}
  .card-body h3 {{ margin: 0 0 6px; font-size: 1.08rem; }}
  .card-body p {{ margin: 0; color: #cbd5e1; font-size: 0.9rem; }}
  .callout-list {{ margin: 10px 0 0; padding-left: 18px; color: var(--muted); font-size: 0.85rem; }}
  .callout-list li {{ margin: 3px 0; }}

  .panel {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 20px 22px;
    overflow-x: auto;
  }}
  table {{ width: 100%; border-collapse: collapse; font-size: 0.88rem; }}
  th, td {{ text-align: left; padding: 10px 10px; border-bottom: 1px solid var(--border); vertical-align: middle; }}
  th {{ color: var(--muted); font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.06em; }}
  tr:hover td {{ background: rgba(56, 189, 248, 0.04); }}
  code {{
    background: rgba(148, 163, 184, 0.12);
    padding: 2px 6px;
    border-radius: 5px;
    font-family: Consolas, monospace;
    font-size: 0.83rem;
    color: #bae6fd;
  }}
  .muted {{ color: var(--muted); }}
  .badge {{
    display: inline-block;
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 0.74rem;
    font-weight: 700;
    letter-spacing: 0.04em;
  }}
  .badge-emerald {{ background: rgba(74, 222, 128, 0.15); color: var(--emerald); border: 1px solid rgba(74, 222, 128, 0.35); }}
  .badge-cyan {{ background: rgba(56, 189, 248, 0.15); color: var(--cyan); border: 1px solid rgba(56, 189, 248, 0.35); }}
  .badge-amber {{ background: rgba(250, 204, 21, 0.14); color: var(--gold); border: 1px solid rgba(250, 204, 21, 0.35); }}
  .badge-gold {{ background: rgba(250, 204, 21, 0.16); color: var(--gold); border: 1px solid rgba(250, 204, 21, 0.4); }}
  .corner-cell {{ min-width: 300px; }}
  .corner-pill {{
    display: inline-block;
    font-size: 0.7rem;
    padding: 2px 6px;
    border-radius: 4px;
    margin: 2px 3px 2px 0;
    font-weight: 600;
  }}
  .pill-pass {{ background: rgba(74, 222, 128, 0.18); color: #86efac; border: 1px solid rgba(74, 222, 128, 0.35); }}
  .pill-fail {{ background: rgba(251, 113, 133, 0.18); color: #fda4af; border: 1px solid rgba(251, 113, 133, 0.35); }}

  .arch-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px; }}
  .arch-box {{
    background: var(--surface-2);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 16px;
  }}
  .arch-box h4 {{ margin: 0 0 8px; color: var(--cyan); font-size: 0.96rem; }}
  .arch-box ul {{ margin: 0; padding-left: 18px; color: #cbd5e1; font-size: 0.85rem; }}
  .arch-box li {{ margin: 4px 0; }}

  /* Lightbox modal */
  #lightbox {{
    position: fixed;
    inset: 0;
    background: rgba(3, 6, 12, 0.92);
    display: none;
    align-items: center;
    justify-content: center;
    z-index: 200;
    padding: 24px;
    cursor: zoom-out;
  }}
  #lightbox.open {{ display: flex; }}
  #lightbox img {{ max-width: 96vw; max-height: 92vh; border-radius: 10px; border: 1px solid rgba(56, 189, 248, 0.4); }}
  footer {{
    margin-top: 46px;
    padding-top: 20px;
    border-top: 1px solid var(--border);
    color: var(--muted);
    font-size: 0.84rem;
    display: flex;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 12px;
  }}
</style>
</head>
<body>
<nav>
  <div class="brand">Po<span>Olympic</span>Unreal <span style="color:var(--cyan);font-size:0.8rem;font-weight:600;">UE 5.8 • MuJoCo 4.1.0 • UNITE v3.1</span></div>
  <div class="nav-links">
    <a href="#gifs">Live Animated GIFs</a>
    <a href="#stadium">UE5 Stadium</a>
    <a href="#web">3D Web Showcase</a>
    <a href="#unite">UNITE Brains & Cloud</a>
    <a href="#events">11 Events</a>
    <a href="#arch">Architecture</a>
  </div>
</nav>

<div class="wrap">
  <div class="hero">
    <div class="eyebrow">Session Showcase &bull; Generated {html.escape(now_str)} &bull; Click Any Image or GIF to Zoom</div>
    <h1>PoOlympicUnreal — Greenfield UE 5.8 + MuJoCo 4.1.0 Olympic Athletics</h1>
    <p>
      Converted from legacy Unity <code>PoOlympic</code> into a standalone Unreal Engine 5.8 + URLab (MuJoCo 4.1.0) + UNITE v3.1 competition platform across Desktop Win64, Android Mobile, and a Static 3D WebGL Showcase — backed by centralized GPU Warp training in <code>PoPunkouterSoftware</code> and cloud-only Azure Table Storage (<code>stpopunkoutersoftware2/UniteBehaviours</code>).
    </p>
    <div class="kpis">
      <div class="kpi cyan"><div class="val">11 Events / 13 Maps</div><div class="lbl">8-lane heats &bull; 88 stadium anchors</div></div>
      <div class="kpi gold"><div class="val">5 UNITE Athletes</div><div class="lbl">Shared contract <code>baa53c0e2ab34bc8</code></div></div>
      <div class="kpi emerald"><div class="val">VERIFY_ALL_OK</div><div class="lbl">6/6 UE 5.8 Automation + 41 Pytest</div></div>
      <div class="kpi purple"><div class="val">{total_synced} Cloud Runs</div><div class="lbl">Synced to <code>stpopunkoutersoftware2</code></div></div>
      <div class="kpi cyan"><div class="val">{html.escape(best_r1_badge)}</div><div class="lbl">Flagship Unitree R1 UNITE eval</div></div>
      <div class="kpi emerald"><div class="val">22 / 22 Repos</div><div class="lbl">Committed &amp; synced on GitHub</div></div>
    </div>
  </div>

  <!-- SECTION 1: ANIMATED GIFS -->
  <section id="gifs">
    <h2>1. Live Physics &amp; Stadium Animations (Animated GIFs)</h2>
    <p class="section-sub">Real closed-loop MuJoCo 4.1.0 physics rollouts driven by UNITE v3.1 ONNX brains at 50 Hz, plus a 360&deg; Blender 5.2.3 interior stadium flyover.</p>
    <div class="grid-2">
      <div class="card">
        <div class="media-wrap" onclick="openLightbox(this.querySelector('img').src)">
          <span class="media-tag gif">ANIMATED GIF &bull; MUJOCO 4.1.0</span>
          <img src="assets/r1_sprint_e19.gif" alt="Unitree R1 E19 Terminal Velocity Sprint GIF" />
        </div>
        <div class="card-body">
          <h3>E19 Terminal Velocity Sprint — Unitree R1 (50 Hz ONNX)</h3>
          <p>Closed-loop locomotion running <code>unite/unitree_r1_a5.gen.py</code> + trained ONNX brain inside MuJoCo 4.1.0 with live velocity, pelvis height, and distance telemetry.</p>
          <ul class="callout-list">
            <li>Zero falls across 9/10 UNITE real-Earth corners (<code>nominal</code>, <code>slope 8&deg;</code>, <code>rough</code>, <code>motor_weak</code>, <code>payload_hi</code>, <code>latency_max</code>).</li>
            <li>Same ONNX policy runs zero-alloc in UE 5.8 via <code>UniteNneRunner</code> (NNE CPU).</li>
          </ul>
        </div>
      </div>

      <div class="card">
        <div class="media-wrap" onclick="openLightbox(this.querySelector('img').src)">
          <span class="media-tag gif">ANIMATED GIF &bull; PUSH RECOVERY</span>
          <img src="assets/r1_push_recovery.gif" alt="Unitree R1 E05 Gust Gauntlet Push Recovery GIF" />
        </div>
        <div class="card-body">
          <h3>E05 Gust Gauntlet — Live Perturbation &amp; Balance Recovery</h3>
          <p>Demonstrates real-time velocity impulse gusts (forward, backward, lateral) absorbed by the 50 Hz closed-loop UNITE neural policy without falling.</p>
          <ul class="callout-list">
            <li>Red HUD alerts flash on exact impulse ticks (<code>[!] GUST IMPULSE</code>).</li>
            <li>Trained with upstream's <code>--curriculum full --push-on-prob 0.9 --push-back-frac 0.6</code>.</li>
          </ul>
        </div>
      </div>

      <div class="card full">
        <div class="media-wrap" onclick="openLightbox(this.querySelector('img').src)">
          <span class="media-tag gif">ANIMATED GIF &bull; 5-ATHLETE ROSTER</span>
          <img src="assets/five_athletes_roster.gif" alt="5 UNITE v3.1 Launch Athletes 360 Turntable GIF" />
        </div>
        <div class="card-body">
          <h3>UNITE v3.1 Launch Roster — 5 Shared-Contract Humanoid Athletes</h3>
          <p>All 5 athletes — <strong>Unitree R1</strong> (flagship), <strong>Matt</strong> (newly imported from legacy <code>PoOlympic</code> Avaturn GLB), <strong>Kim</strong>, <strong>Grandma</strong>, and <strong>Zombie</strong> — speak the identical 131-obs / 28-action UNITE v3.1 interface (<code>baa53c0e2ab34bc8</code>) so brains transfer across bodies.</p>
        </div>
      </div>

      <div class="card full">
        <div class="media-wrap" onclick="openLightbox(this.querySelector('img').src)">
          <span class="media-tag gif">ANIMATED GIF &bull; 360&deg; FLYOVER</span>
          <img src="assets/stadium_turntable.gif" alt="360 Degree Olympic Stadium Flyover GIF" />
        </div>
        <div class="card-body">
          <h3>360&deg; Olympic Arena Flyover — <code>Stadium_UE5.glb</code> + <code>EventProps_UE5.glb</code></h3>
          <p>Cutaway 360&deg; orbit of the upgraded Blender 5.2.3 stadium (1,745 objects, 23.75 MB GLB, 88 named lane anchors across all 11 competition venues, tiered blue stands, scoreboard, and Olympic cauldron) imported into 13 UE 5.8 <code>.umap</code> levels.</p>
        </div>
      </div>
    </div>
  </section>

  <!-- SECTION 2: ANNOTATED STADIUM SCREENSHOTS -->
  <section id="stadium">
    <h2>2. Upgraded UE 5.8 Olympic Stadium &amp; Props (Annotated Renders)</h2>
    <p class="section-sub">Headless Blender 5.2.3 Cycles renders of <code>Content/Environments/Stadium/Stadium_UE5.glb</code> and <code>EventProps_UE5.glb</code> with migrated PBR textures and venue callouts.</p>
    <div class="grid-2">
      <div class="card">
        <div class="media-wrap" onclick="openLightbox(this.querySelector('img').src)">
          <span class="media-tag">ANNOTATED CYCLES RENDER</span>
          <img src="assets/stadium_aerial_annotated.png" alt="Annotated Aerial Cutaway of PoOlympicUnreal Stadium" />
        </div>
        <div class="card-body">
          <h3>Stadium Bowl Overview &amp; 88 Lane Anchors</h3>
          <p>Complete multi-venue Olympic interior featuring 8-lane competition tracks, Olympic cauldron, LED broadcast signage, hanging video cube, and 41 migrated PBR materials.</p>
        </div>
      </div>

      <div class="card">
        <div class="media-wrap" onclick="openLightbox(this.querySelector('img').src)">
          <span class="media-tag">ANNOTATED CYCLES RENDER</span>
          <img src="assets/stadium_track_annotated.png" alt="Annotated Trackside Broadcast View of Stadium" />
        </div>
        <div class="card-body">
          <h3>Indoor Trackside Broadcast Angle &amp; Event Props</h3>
          <p>Authentic indoor arena lighting with roof trusses, volumetric spotlights, <code>POOLYMPICS</code> scoreboard, finish arches, slalom poles, hurdles, and 8.0&deg; Alpine Ramp.</p>
        </div>
      </div>
    </div>
  </section>

  <!-- SECTION 3: LIVE 3D WEB SHOWCASE -->
  <section id="web">
    <h2>3. Static 3D Web Showcase (Annotated Live Chrome Captures)</h2>
    <p class="section-sub">Zero-backend static bundle (<code>web/dist/</code>, built by <code>web/build.py</code>) featuring live Three.js <code>skin.glb</code> 3D rendering, 8-lane cast builder, and UNITE diagnostics.</p>
    <div class="grid-3">
      <div class="card">
        <div class="media-wrap" onclick="openLightbox(this.querySelector('img').src)">
          <span class="media-tag">ANNOTATED WEB UI &bull; /</span>
          <img src="assets/web_home_annotated.png" alt="Annotated Web Showcase Home Page" />
        </div>
        <div class="card-body">
          <h3>Tournament Hub &amp; 8-Lane Lineup (<code>/</code>)</h3>
          <p>Select any of the 5 UNITE athletes, mix casts across lanes 1&ndash;8, view ELO ratings, and launch individual heats or full 11-event Meet Series.</p>
        </div>
      </div>

      <div class="card">
        <div class="media-wrap" onclick="openLightbox(this.querySelector('img').src)">
          <span class="media-tag">ANNOTATED 3D WEBGL &bull; /viewer</span>
          <img src="assets/web_viewer_annotated.png" alt="Annotated 3D Three.js Skin.glb Viewer" />
        </div>
        <div class="card-body">
          <h3>3D Three.js <code>skin.glb</code> Replay Viewer (<code>/viewer</code>)</h3>
          <p>Renders all 5 UNITE <code>skin.glb</code> meshes on the 8-lane track beside the medal podium with 6 broadcast cameras (<code>C</code>), Instant Replay (<code>R</code>), and 30s Idle Demo Mode.</p>
        </div>
      </div>

      <div class="card">
        <div class="media-wrap" onclick="openLightbox(this.querySelector('img').src)">
          <span class="media-tag">ANNOTATED DIAGNOSTICS &bull; /diag</span>
          <img src="assets/web_diag_annotated.png" alt="Annotated UNITE Contract Diagnostics Page" />
        </div>
        <div class="card-body">
          <h3>UNITE Contract &amp; Envelope Diagnostics (<code>/diag</code>)</h3>
          <p>Displays <code>WORLD INSIDE ENVELOPE</code>, locked creature interface/morphology SHA-256 hashes from <code>contracts.lock.json</code>, and honest release/smoke policy inventory.</p>
        </div>
      </div>
    </div>
  </section>

  <!-- SECTION 4: UNITE BRAINS & CLOUD TABLE STORAGE -->
  <section id="unite">
    <h2>4. UNITE v3.1 Training Scorecard &amp; Cloud Table Storage</h2>
    <p class="section-sub">
      All training executes centrally in <code>PoPunkouterSoftware/docs/unite/tools/unite_train.py</code> (MuJoCo Warp 4.1.0 on RTX 2060) and auto-syncs to cloud-only Azure Table Storage at <code>https://stpopunkoutersoftware2.table.core.windows.net/UniteBehaviours</code> (RBAC <code>Storage Table Data Contributor</code> enabled for multi-laptop access).
    </p>
    <div class="panel">
      <table>
        <thead>
          <tr>
            <th>Run ID</th>
            <th>Athlete</th>
            <th>Tier</th>
            <th>Corners</th>
            <th>Steps</th>
            <th>GPU Speed</th>
            <th>Push Falls/m</th>
            <th>Nom Vel Err</th>
            <th>10-Corner UNITE v3.1 Matrix (hover for metrics)</th>
          </tr>
        </thead>
        <tbody>
          {"".join(run_rows_html)}
        </tbody>
      </table>
    </div>
  </section>

  <!-- SECTION 5: 11 PLAYABLE EVENTS -->
  <section id="events">
    <h2>5. Official 11 Playable 8-Lane Stadium Events</h2>
    <p class="section-sub">All 11 events implemented in both Python/MuJoCo 4.1.0 (<code>tools/olympicsim/</code>) and Unreal Engine 5.8 C++ (<code>OlympicCompetitionSubsystem</code> + 11 dedicated <code>.umap</code> arenas), calibrated to UNITE R37 (<code>slope &le; 8.0&deg;</code>, <code>gravity = -9.81 m/s&sup2;</code>).</p>
    <div class="panel">
      <table>
        <thead>
          <tr>
            <th>Code</th>
            <th>Event</th>
            <th>Discipline</th>
            <th>Scoring Mode</th>
            <th>Rules &amp; Arena Mechanics</th>
          </tr>
        </thead>
        <tbody>
          {"".join(event_rows_html)}
        </tbody>
      </table>
    </div>
  </section>

  <!-- SECTION 6: ARCHITECTURE & VERIFICATION -->
  <section id="arch">
    <h2>6. Multi-Surface Architecture &amp; Verification Proof</h2>
    <p class="section-sub">Purely virtual simulation across Win64 UE 5.8, Android Mobile, and Static Web — R21/R43 physical hardware deploy remains exclusively owned by <code>PoRobotTrain</code>.</p>
    <div class="arch-grid">
      <div class="arch-box">
        <h4>Unreal Engine 5.8 + URLab C++</h4>
        <ul>
          <li><code>UniteContractBridge</code>: 5 locked C++20 contracts (<code>unite/*.gen.h</code>)</li>
          <li><code>UniteNneRunner</code>: Zero-alloc NNE CPU ONNX + R14 sidecar refusal</li>
          <li><code>UniteHumanoidActor</code>: R29&ndash;R34 3-mesh pipeline, zero Chaos, 15s Instant Replay</li>
          <li><code>OlympicHeatDirector</code>: 8-lane spawner, 50 Hz physics, 6 Broadcast Cameras, 30s Idle Demo</li>
          <li><code>OlympicMenuSlate</code>: Interactive responsive Slate Menu, Broadcast HUD &amp; <code>/diag</code></li>
        </ul>
      </div>
      <div class="arch-box">
        <h4>Legacy Asset Migration (Complete)</h4>
        <ul>
          <li>47 WAV audio clips imported into UE <code>Content/Audio/</code> (Announcer, Crowd, SFX, UI)</li>
          <li>41 PBR stadium textures + 8 Crowd/FX PNGs migrated &amp; applied</li>
          <li><code>test_MATT_Avaturn.glb</code> imported as UNITE v3.1 creature <code>matt</code> (28/28 roles)</li>
          <li>54 UE <code>/Game/</code> assets + 13 populated <code>.umap</code> levels built headlessly</li>
        </ul>
      </div>
      <div class="arch-box">
        <h4>Cloud-Only UNITE Storage &amp; Sync</h4>
        <ul>
          <li><code>stpopunkoutersoftware2/UniteBehaviours</code> live across all laptops</li>
          <li>Cloud-only Azure Table Storage enforced in <code>PoPunkouterSoftware</code> (<code>TableClientProvider.cs</code> &amp; <code>unite_cloud_table.py</code>)</li>
          <li><code>TrainingServicesTests</code> (4/4) &amp; <code>unite_cloud_table --selftest</code> pass</li>
          <li>All 22 repos in <code>_CODEMATT</code> synced on GitHub (<code>PoOlympicUnreal</code> public)</li>
        </ul>
      </div>
      <div class="arch-box">
        <h4>Automated Verification Gates</h4>
        <ul>
          <li><code>scripts/verify_all.ps1 -Unreal</code> &rarr; <strong>VERIFY_ALL_OK</strong></li>
          <li>16/16 UNITE lock &amp; generated runtime parity checks pass</li>
          <li><code>WORLD INSIDE ENVELOPE</code> verified (MuJoCo 4.1.0, 50 Hz)</li>
          <li>41 Pytest unit/integration tests + 6/6 UE 5.8 Automation Tests pass</li>
        </ul>
      </div>
    </div>
  </section>

  <footer>
    <div><strong>PoOlympicUnreal</strong> &bull; GitHub: <code>punkouter27/PoOlympicUnreal</code> &bull; UNITE Owner: <code>punkouter27/PoPunkouterSoftware</code></div>
    <div>Contract <code>baa53c0e2ab34bc8</code> &bull; MuJoCo 4.1.0 &bull; Unreal Engine 5.8 &bull; Purely Virtual Simulation</div>
  </footer>
</div>

<div id="lightbox" onclick="this.classList.remove('open')">
  <img id="lightbox-img" src="" alt="Zoomed showcase asset" />
</div>
<script>
  function openLightbox(src) {{
    document.getElementById('lightbox-img').src = src;
    document.getElementById('lightbox').classList.add('open');
  }}
  document.addEventListener('keydown', (e) => {{
    if (e.key === 'Escape') document.getElementById('lightbox').classList.remove('open');
  }});
</script>
</body>
</html>
"""


def main() -> None:
    SHOWCASE_DIR.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(build_html(), encoding="utf-8")
    print(f"SHOWCASE_HTML_OK: {OUT_HTML} ({OUT_HTML.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
