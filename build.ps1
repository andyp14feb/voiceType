# Builds VoiceType.exe into dist\VoiceType\ and copies config files next to it.
# Run from the project root: .\build.ps1
# Pass -Force to rebuild even if dist\VoiceType\ was already built from the
# exact same commit (clean working tree).
param(
    [switch]$Force
)

$ErrorActionPreference = "Stop"

# ---- Build log: every run is recorded to build_logs\, keeping only the
# 10 most recent (older ones are deleted automatically) ----
$buildLogsDir = Join-Path $PSScriptRoot "build_logs"
New-Item -ItemType Directory -Force -Path $buildLogsDir | Out-Null
$buildLogPath = Join-Path $buildLogsDir ("build_{0}.log" -f (Get-Date -Format "yyyyMMdd_HHmmss"))
Start-Transcript -Path $buildLogPath | Out-Null

trap {
    Write-Output "Build GAGAL: $_"
    Stop-Transcript | Out-Null
    throw $_
}

# ---- Figure out the commit this build would be built from, so we can skip
# a redundant rebuild of the exact same commit (unless -Force is given) and
# stamp build_info.txt with it for traceability. ----
$gitCommit = "unknown"
$gitDirty = $false
try {
    $rev = (git rev-parse --short HEAD 2>$null)
    if ($LASTEXITCODE -eq 0 -and $rev) {
        $gitCommit = $rev.Trim()
        $gitDirty = [bool](git status --porcelain 2>$null)
    }
} catch {
    # git not available / not a repo - fall back to "unknown", still buildable.
}
$buildCommitTag = if ($gitDirty) { "$gitCommit-dirty" } else { $gitCommit }

$existingBuildInfo = "dist\VoiceType\build_info.txt"
if ((Test-Path $existingBuildInfo) -and -not $Force) {
    $prevCommitLine = Get-Content $existingBuildInfo | Where-Object { $_ -match '^Commit:' } | Select-Object -First 1
    $prevCommit = if ($prevCommitLine) { ($prevCommitLine -split ':', 2)[1].Trim() } else { $null }
    if ($prevCommit -and $prevCommit -eq $buildCommitTag -and -not $gitDirty) {
        Write-Output "dist\VoiceType sudah dibuild dari commit yang sama ($buildCommitTag) - build dilewati."
        Write-Output "Pakai '.\build.ps1 -Force' untuk build ulang paksa."
        Stop-Transcript | Out-Null
        Get-ChildItem $buildLogsDir -Filter "build_*.log" |
            Sort-Object LastWriteTime -Descending |
            Select-Object -Skip 10 |
            Remove-Item -Force
        exit 0
    }
}

# PyInstaller needs to delete the old dist\VoiceType\VoiceType.exe, which
# fails with "Access is denied" if the app (or its tray icon) is still
# running - stop it first instead of silently keeping a stale .exe.
$running = Get-Process -Name VoiceType -ErrorAction SilentlyContinue
if ($running) {
    Write-Output "VoiceType.exe masih berjalan - menutupnya dulu sebelum build ..."
    $running | Stop-Process -Force
    # Stop-Process returns before the OS has necessarily released the
    # process's file handles (on the .exe itself and its _internal DLLs) -
    # writing over those too soon can silently leave a stale/incomplete
    # dist\VoiceType\ even though PyInstaller logs "completed successfully".
    # Wait for it to actually be gone instead of a fixed short sleep.
    $running | ForEach-Object { $_.WaitForExit(10000) }
    Start-Sleep -Seconds 2
}

# Remove the old dist\VoiceType\ ourselves, with retries, instead of
# letting PyInstaller's own remove-then-recreate race against whatever
# else (antivirus real-time scan, search indexer) can briefly grab a
# lock on a just-deleted path - that race is what caused "Access is
# denied" on os.makedirs() even with nothing obviously holding the file.
function Remove-DistVoiceType {
    if (-not (Test-Path dist\VoiceType)) { return }
    # dist\VoiceType\_models can contain large (100+MB) model blobs left
    # over from an earlier interrupted build - Windows Defender's
    # real-time scan of a file that size can itself take several seconds
    # (more on a low-memory machine), so give this a generous budget
    # rather than giving up after a couple of quick retries.
    for ($i = 1; $i -le 10; $i++) {
        try {
            Remove-Item dist\VoiceType -Recurse -Force -ErrorAction Stop
            return
        } catch {
            Write-Output "dist\VoiceType masih terkunci, coba lagi ($i/10) ..."
            Start-Sleep -Seconds 5
        }
    }
    throw "Tidak bisa menghapus dist\VoiceType (terkunci terus-menerus). Tutup Explorer/antivirus yang mungkin membuka folder itu, lalu coba lagi."
}

venv\Scripts\python.exe -m pip install -r requirements-dev.txt -q

if (-not (Test-Path voicetype\icon.ico)) {
    venv\Scripts\python.exe generate_icon.py
}

# The same transient lock (antivirus/indexer briefly holding a handle on a
# just-deleted path) can also hit PyInstaller mid-build, not just our own
# cleanup above - so retry the whole PyInstaller pass a few times too
# rather than giving up on the first "Access is denied".
$builtOk = $false
for ($attempt = 1; $attempt -le 3; $attempt++) {
    Remove-DistVoiceType

    venv\Scripts\python.exe -m PyInstaller `
      --name VoiceType `
      --onedir `
      --windowed `
      --noconfirm `
      --icon voicetype\icon.ico `
      --collect-all sounddevice `
      --collect-all pystray `
      --collect-all pynput `
      --collect-all PIL `
      --collect-all faster_whisper `
      --collect-all ctranslate2 `
      --collect-all onnxruntime `
      --collect-all av `
      --collect-all huggingface_hub `
      --collect-all tokenizers `
      main.py

    if ($LASTEXITCODE -eq 0 -and (Test-Path dist\VoiceType\VoiceType.exe)) {
        $builtOk = $true
        break
    }
    Write-Output "Build PyInstaller gagal (percobaan $attempt/3, kemungkinan file terkunci sesaat) - coba lagi ..."
    Start-Sleep -Seconds 3
}
if (-not $builtOk) {
    throw "PyInstaller tetap gagal setelah 3 percobaan - lihat error di atas. Build dihentikan, dist\VoiceType\ TIDAK diperbarui."
}

if (Test-Path config.yaml) {
    Copy-Item config.yaml dist\VoiceType\config.yaml -Force
} else {
    Copy-Item config_sample.yaml dist\VoiceType\config.yaml -Force
    Write-Output "config.yaml belum ada, pakai config_sample.yaml sebagai default. Jangan lupa isi groq_api_key di dist\VoiceType\config.yaml"
}
Copy-Item config_sample.yaml dist\VoiceType\config_sample.yaml -Force

# icon.ico is only baked into VoiceType.exe's own resource by --icon above
# (that's what Explorer/Start Menu/taskbar show for the .exe itself) - it
# is not bundled as a readable file for the app's own code. Copy it next
# to the .exe (same place config.yaml/build_info.txt already live) so the
# tray icon can load the real artwork instead of a plain colored dot.
New-Item -ItemType Directory -Force -Path dist\VoiceType\voicetype | Out-Null
Copy-Item voicetype\icon.ico dist\VoiceType\voicetype\icon.ico -Force

$appVersion = (venv\Scripts\python.exe -c "from voicetype.version import VERSION; print(VERSION)").Trim()
if ($appVersion -match '-dev$|-unknown$') {
    throw "Gagal menghitung versi dari git (dapat '$appVersion') - kemungkinan 'git' sempat gagal dipanggil (lihat pesan [version.py] di atas). Build dihentikan supaya installer TIDAK dibuat dengan versi salah. Coba jalankan lagi."
}
@(
    "Date: $(Get-Date -Format 'yyyy-MM-dd HH:mm')"
    "Commit: $buildCommitTag"
    "Version: $appVersion"
) | Out-File -FilePath dist\VoiceType\build_info.txt -Encoding utf8

# Pre-download the whisper_small model so the build works offline right
# away - whisper_small is also the automatic fallback target, so this
# must always be available even if the user's chosen engine is groq or
# whisper_medium.
#
# The cache lives in a persistent folder OUTSIDE dist\VoiceType (which
# Remove-DistVoiceType wipes on every rebuild) so a rebuild doesn't
# re-download a model it already has. huggingface_hub itself already
# checks the Hub for a newer revision (a cheap request) and only
# downloads the blob when it's actually missing/changed - that check
# only works if the cache survives between builds. The cache is then
# copied (not re-downloaded) into dist\VoiceType\_models.
$modelCacheDir = Join-Path $PSScriptRoot "_models_cache"
New-Item -ItemType Directory -Force -Path $modelCacheDir | Out-Null
Write-Output "Memeriksa model whisper_small (cache persisten: $modelCacheDir) ..."
$env:HF_HOME = (Resolve-Path $modelCacheDir).Path
venv\Scripts\python.exe -c "from faster_whisper import WhisperModel; WhisperModel('small', device='cpu', compute_type='int8'); print('whisper_small model siap di cache.')"

New-Item -ItemType Directory -Force -Path dist\VoiceType\_models | Out-Null
Copy-Item (Join-Path $modelCacheDir '*') dist\VoiceType\_models -Recurse -Force

Write-Output "Selesai. Hasil build ada di dist\VoiceType\VoiceType.exe"

Stop-Transcript | Out-Null

# Keep only the 10 most recent build logs.
Get-ChildItem $buildLogsDir -Filter "build_*.log" |
    Sort-Object LastWriteTime -Descending |
    Select-Object -Skip 10 |
    Remove-Item -Force
