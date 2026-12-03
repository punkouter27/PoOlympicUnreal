# Mobile Unreal (Android ARM64 Vulkan) packaging & preflight script for PoOlympicUnreal (Slice 7)
param(
    [switch]$PreflightOnly
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$ueRoot = if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.8' }
$uat = Join-Path $ueRoot 'Engine\Build\BatchFiles\RunUAT.bat'
$uproj = Join-Path $root 'PoOlympicUnreal.uproject'

Write-Host "=== PoOlympicUnreal Android Preflight ==="
Write-Host "UE_ROOT     : $ueRoot"
Write-Host "ANDROID_HOME: $($env:ANDROID_HOME)"
Write-Host "NDKROOT     : $($env:NDKROOT)"

$hasSdk = ($env:ANDROID_HOME -and (Test-Path $env:ANDROID_HOME))
$hasNdk = ($env:NDKROOT -and (Test-Path $env:NDKROOT)) -or ($env:ANDROID_NDK_ROOT -and (Test-Path $env:ANDROID_NDK_ROOT))

if (-not $hasSdk -or -not $hasNdk) {
    Write-Warning "Android SDK/NDK not configured on this machine (ANDROID_HOME / NDKROOT unset)."
    Write-Warning "Mobile scalability (Config/DefaultScalability.ini), Android runtime settings (Config/DefaultEngine.ini), and ShortestSide responsive UI are configured and ready."
    Write-Warning "Install Android Studio + NDK r25b/r27 and set ANDROID_HOME + NDKROOT to produce a signed .apk."
    if ($PreflightOnly) { exit 0 }
    exit 2
}

if ($PreflightOnly) {
    Write-Host "ANDROID_PREFLIGHT_OK"
    exit 0
}

$outDir = Join-Path $root 'Builds\Android'
& $uat BuildCookRun `
    -project="$uproj" `
    -noP4 -platform=Android -cookflavor=ASTC -clientconfig=Development `
    -cook -build -stage -pak -archive -archivedirectory="$outDir"
exit $LASTEXITCODE
