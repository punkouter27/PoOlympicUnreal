# Clone, patch and build URLab (MuJoCo 4.1.0, mjVERSION_HEADER 4001000) for PoOlympicUnreal (UE 5.8).
# Plugins/UnrealRoboticsLab is git-ignored (~2.3 GB); run this once after a fresh clone to enable live in-editor MuJoCo 4.1.0.
$ErrorActionPreference = 'Stop'
$UrlabBase = 'efbc5e2'
$MuJoCoPin = '4001000'
$root   = Split-Path -Parent $PSScriptRoot
$plugin = Join-Path $root 'Plugins/UnrealRoboticsLab'
$patch  = Join-Path $root 'Plugins/urlab_poolympic.patch'

if (-not (Test-Path $plugin)) {
    if (-not (Test-Path $patch)) { throw "Missing URLab patch file at $patch" }
    git clone https://github.com/URLab-Sim/UnrealRoboticsLab $plugin
    if ($LASTEXITCODE) { throw 'git clone failed' }
    git -C $plugin checkout -q $UrlabBase
    git -C $plugin -c user.name=setup_urlab -c user.email=setup_urlab@localhost am $patch
    if ($LASTEXITCODE) { throw 'git am of Plugins/urlab_poolympic.patch failed' }
    git -C $plugin submodule update --init --recursive
    if ($LASTEXITCODE) { throw 'submodule update failed' }
}

$ver = Select-String -Path (Join-Path $plugin 'third_party/MuJoCo/src/include/mujoco/mujoco.h') -Pattern '#define mjVERSION_HEADER (\d+)' |
    ForEach-Object { $_.Matches[0].Groups[1].Value }
if ($ver -ne $MuJoCoPin) { throw "URLab MuJoCo is $ver, PoOlympicUnreal pins 4.1.0 ($MuJoCoPin)" }

# CoACD's build.ps1 hard-codes Visual Studio 17 2022; patch to VS 18 2026 when only VS 2026 is installed.
$vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
$coacd   = Join-Path $plugin 'third_party/CoACD/build.ps1'
if ((Test-Path $vswhere) -and -not (& $vswhere -version '[17.0,18.0)' -property installationPath) -and
    (& $vswhere -version '[18.0,19.0)' -property installationPath)) {
    (Get-Content -Raw $coacd).Replace('"Visual Studio 17 2022"', '"Visual Studio 18 2026"') | Set-Content -NoNewline $coacd
}

Push-Location (Join-Path $plugin 'third_party')
try { powershell -ExecutionPolicy Bypass -File .\build_all.ps1 } finally { Pop-Location }

# Enable UnrealRoboticsLab in PoOlympicUnreal.uproject if not yet listed
$uprojPath = Join-Path $root 'PoOlympicUnreal.uproject'
$uproj = Get-Content $uprojPath -Raw | ConvertFrom-Json
if (-not ($uproj.Plugins | Where-Object { $_.Name -eq 'UnrealRoboticsLab' })) {
    $uproj.Plugins += [PSCustomObject]@{ Name = 'UnrealRoboticsLab'; Enabled = $true }
    $uproj | ConvertTo-Json -Depth 6 | Set-Content $uprojPath -Encoding UTF8
}

$uePython = Join-Path $(if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.8' }) 'Engine\Binaries\ThirdParty\Python3\Win64\python.exe'
if (Test-Path $uePython) {
    & $uePython -m pip install --disable-pip-version-check -q trimesh numpy scipy networkx Pillow
    $ini = Join-Path $plugin 'Config/LocalUnrealRoboticsLab.ini'
    [IO.File]::WriteAllText($ini, "[PythonSettings]`nPythonPath=$uePython`n")
    Write-Host "URLab ready (MuJoCo 4.1.0, UE Python configured at $ini)"
}
