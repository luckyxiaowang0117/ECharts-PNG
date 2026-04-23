$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$root = Split-Path -Parent $PSScriptRoot
$appName = "ECharts 图表导出图片工具"
$buildRoot = Join-Path $root "build_output"
$pyiDist = Join-Path $buildRoot "pyi_dist"
$pyiWork = Join-Path $buildRoot "pyi_build"
$releaseDir = Join-Path $root "release"
$launcher = Join-Path $root "图表生成脚本.py"
$icon = Join-Path $root "logo.ico"
$versionFile = Join-Path $PSScriptRoot "version_info.txt"
$issFile = Join-Path $PSScriptRoot "EChartsExportTool.iss"
$targetInstaller = Join-Path $releaseDir "ECharts-图表导出图片工具-V1.0-Setup.exe"
$distPath = Join-Path $root "dist"

$possibleIscc = @(
    "D:\Inno Setup 6\ISCC.exe",
    "C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
    "C:\Program Files\Inno Setup 6\ISCC.exe"
)

$iscc = $possibleIscc | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) {
    throw "ISCC.exe not found. Please install Inno Setup Compiler or update build/create_installer.ps1."
}

Push-Location $root
try {
    & npm.cmd run build

    if (-not (Test-Path $distPath)) {
        throw "dist directory not found: $distPath"
    }

    Remove-Item $buildRoot -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item $releaseDir -Recurse -Force -ErrorAction SilentlyContinue
    New-Item -ItemType Directory -Force -Path $pyiDist, $pyiWork, $releaseDir | Out-Null

    pyinstaller `
        --noconfirm `
        --clean `
        --onedir `
        --noconsole `
        --name "$appName" `
        --icon "$icon" `
        --version-file "$versionFile" `
        --add-data "$distPath;dist" `
        --hidden-import webview `
        --collect-submodules webview `
        --distpath "$pyiDist" `
        --workpath "$pyiWork" `
        --specpath "$buildRoot" `
        "$launcher"

    $appOutput = Join-Path $pyiDist $appName
    Copy-Item $icon -Destination (Join-Path $appOutput "logo.ico") -Force

    & $iscc $issFile

    if (-not (Test-Path $targetInstaller)) {
        throw "Installer was not created: $targetInstaller"
    }

    Write-Host "Installer created:" $targetInstaller
}
finally {
    Pop-Location
}
