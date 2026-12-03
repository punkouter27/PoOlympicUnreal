# PoOlympicUnreal Real-Earth Simulation Benchmark Kit (UNITE R42)
# Measures MuJoCo 4.1.0 steps_per_s on unitree_r1_a5 and writes data/benchmark_history.json.
param(
    [string]$Creature = 'unitree_r1_a5',
    [int]$Steps = 2000
)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$pyCode = @"
import json, platform, time
from pathlib import Path
import mujoco
import numpy as np

root = Path(r'$root')
unite = root.parent / 'PoPunkouterSoftware' / 'docs' / 'unite'
scene = unite / 'creatures' / '$Creature' / 'scene.xml'
model = mujoco.MjModel.from_xml_path(str(scene))
data = mujoco.MjData(model)
mujoco.mj_resetDataKeyframe(model, data, 0) if model.nkey > 0 else mujoco.mj_resetData(model, data)

# Warmup
for _ in range(100):
    mujoco.mj_step(model, data)

t0 = time.perf_counter()
for _ in range($Steps):
    mujoco.mj_step(model, data)
dt = time.perf_counter() - t0
sps = $Steps / dt
rec = {
    'creature': '$Creature',
    'mujoco': mujoco.__version__,
    'steps': $Steps,
    'wall_s': round(dt, 4),
    'steps_per_s': round(sps, 1),
    'machine': platform.node(),
    'cpu': platform.processor(),
    'timestamp_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
}
hist_path = root / 'data' / 'benchmark_history.json'
hist = json.loads(hist_path.read_text(encoding='utf-8')) if hist_path.exists() else []
hist.append(rec)
hist_path.write_text(json.dumps(hist, indent=2) + '\n', encoding='utf-8')
print(json.dumps(rec, indent=2))
"@
Push-Location $root
try {
    uv run python -c $pyCode
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
