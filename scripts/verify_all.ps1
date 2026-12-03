# PoOlympicUnreal full verification gate (UNITE v3.1 + Python + Web + optional Unreal 5.8)
param(
    [switch]$Unreal
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Push-Location $root
try {
    Write-Host "=== 1. UNITE Contract Lock & Runtimes Check (R26) ==="
    uv run ..\PoPunkouterSoftware\docs\unite\tools\adopt_creature.py --check --out-dir unite
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "=== 2. UNITE Real-Earth World Envelope Check (R37) ==="
    uv run ..\PoPunkouterSoftware\docs\unite\tools\check_training.py world data\world.json
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "=== 3. Python Lint (ruff) ==="
    uv run ruff check .
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "=== 4. Static Web Showcase Build ==="
    uv run python web\build.py
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "=== 5. Pytest Suite ==="
    uv run pytest -q
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "=== 6. Android Mobile Preflight ==="
    powershell -ExecutionPolicy Bypass -File tools\android\package_android.ps1 -PreflightOnly
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    if ($Unreal) {
        $ueRoot = if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.8' }
        $buildBat = Join-Path $ueRoot 'Engine\Build\BatchFiles\Build.bat'
        $editorCmd = Join-Path $ueRoot 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
        $uproj = Join-Path $root 'PoOlympicUnreal.uproject'

        Write-Host "=== 7. UE 5.8 Editor Win64 Build ==="
        & $buildBat PoOlympicUnrealEditor Win64 Development -Project="$uproj" -WaitMutex -FromMsBuild
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

        Write-Host "=== 8. UE 5.8 Automation Tests (PoOlympic) ==="
        & $editorCmd "$uproj" -ExecCmds="Automation RunTests PoOlympic; Quit" -unattended -nop4 -nosplash -NullRHI -stdout -FullStdOutLogOutput
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }

    Write-Host "VERIFY_ALL_OK"
} finally {
    Pop-Location
}
