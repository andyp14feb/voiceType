# Builds VoiceType.exe (via build.ps1) and packages it into a single
# Windows installer, dist_installer\VoiceType-Setup.exe, using Inno
# Setup (installer.iss). Run from the project root: .\build_installer.ps1
#
# Pass -SkipAppBuild if dist\VoiceType\ is already up to date and you
# only want to re-run the installer packaging step.

param(
    [switch]$SkipAppBuild
)

$ErrorActionPreference = "Stop"

function Find-ISCC {
    $fromPath = Get-Command ISCC.exe -ErrorAction SilentlyContinue
    if ($fromPath) { return $fromPath.Source }

    $candidates = @(
        "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
        "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
        "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
    )
    foreach ($path in $candidates) {
        if (Test-Path $path) { return $path }
    }
    return $null
}

$iscc = Find-ISCC
if (-not $iscc) {
    Write-Output "Inno Setup (ISCC.exe) tidak ditemukan - menginstall lewat winget ..."
    winget install --id JRSoftware.InnoSetup -e --accept-source-agreements --accept-package-agreements
    $iscc = Find-ISCC
    if (-not $iscc) {
        throw "Inno Setup masih tidak ditemukan setelah install. Install manual dari https://jrsoftware.org/isdl.php lalu jalankan script ini lagi."
    }
}

if (-not $SkipAppBuild) {
    Write-Output "Menjalankan build.ps1 untuk membuat dist\VoiceType\ ..."
    & .\build.ps1
}

if (-not (Test-Path "dist\VoiceType\VoiceType.exe")) {
    throw "dist\VoiceType\VoiceType.exe tidak ditemukan. Jalankan .\build.ps1 dulu (tanpa -SkipAppBuild)."
}

New-Item -ItemType Directory -Force -Path dist_installer | Out-Null

# Pass the just-built app's actual version (X.Y.Z, Z = git commit count -
# see voicetype/version.py) and commit through to the installer, so
# AppVersion always matches what the .exe itself reports instead of a
# hardcoded fallback in installer.iss going stale, and the .exe's own
# filename carries exactly when/from which commit it was built.
$appVersion = $null
$buildCommit = $null
$buildInfoPath = "dist\VoiceType\build_info.txt"
if (Test-Path $buildInfoPath) {
    $versionLine = Get-Content $buildInfoPath | Where-Object { $_ -match '^Version:' } | Select-Object -First 1
    if ($versionLine) {
        $appVersion = ($versionLine -split ':', 2)[1].Trim()
    }
    $commitLine = Get-Content $buildInfoPath | Where-Object { $_ -match '^Commit:' } | Select-Object -First 1
    if ($commitLine) {
        $buildCommit = ($commitLine -split ':', 2)[1].Trim()
    }
}
if (-not $appVersion) {
    Write-Output "Tidak bisa membaca versi dari $buildInfoPath - installer akan pakai versi fallback di installer.iss."
}

$outputBaseFilename = $null
if ($buildCommit) {
    $buildTimestamp = Get-Date -Format "yyyyMMddHHmm"
    $outputBaseFilename = "VoiceType-Setup_${buildTimestamp}_${buildCommit}"
} else {
    Write-Output "Tidak bisa membaca commit dari $buildInfoPath - installer akan pakai nama file fallback di installer.iss."
}

Write-Output "Membuat installer dengan Inno Setup ..."
$isccArgs = @()
if ($appVersion) { $isccArgs += "/DMyAppVersionOverride=$appVersion" }
if ($outputBaseFilename) { $isccArgs += "/DMyOutputBaseFilenameOverride=$outputBaseFilename" }
& $iscc @isccArgs installer.iss
if ($LASTEXITCODE -ne 0) {
    throw "ISCC gagal (exit code $LASTEXITCODE) - lihat error di atas."
}

$finalName = if ($outputBaseFilename) { "$outputBaseFilename.exe" } else { "VoiceType-Setup.exe" }
Write-Output "Selesai. Installer ada di dist_installer\$finalName"
