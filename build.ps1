# Builds VoiceType.exe into dist\VoiceType\ and copies config files next to it.
# Run from the project root: .\build.ps1

$ErrorActionPreference = "Stop"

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

venv\Scripts\python.exe -m pip install -r requirements-dev.txt -q

if (-not (Test-Path voicetype\icon.ico)) {
    venv\Scripts\python.exe generate_icon.py
}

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
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller gagal (exit code $LASTEXITCODE) - lihat error di atas. Build dihentikan, dist\VoiceType\ TIDAK diperbarui."
}
if (-not (Test-Path dist\VoiceType\VoiceType.exe)) {
    throw "dist\VoiceType\VoiceType.exe tidak ada setelah PyInstaller selesai (kemungkinan file terkunci atau dihapus antivirus). Build dihentikan - coba jalankan lagi."
}

if (Test-Path config.yaml) {
    Copy-Item config.yaml dist\VoiceType\config.yaml -Force
} else {
    Copy-Item config_sample.yaml dist\VoiceType\config.yaml -Force
    Write-Output "config.yaml belum ada, pakai config_sample.yaml sebagai default. Jangan lupa isi groq_api_key di dist\VoiceType\config.yaml"
}
Copy-Item config_sample.yaml dist\VoiceType\config_sample.yaml -Force

Get-Date -Format "yyyy-MM-dd HH:mm" | Out-File -FilePath dist\VoiceType\build_info.txt -Encoding utf8 -NoNewline

# Pre-download the whisper_small model into a folder next to the .exe
# (main.py points HF_HOME there when frozen) so the build works offline
# right away - whisper_small is also the automatic fallback target, so
# this must always be available even if the user's chosen engine is groq
# or whisper_medium.
Write-Output "Mengunduh model whisper_small ke dist\VoiceType\_models (sekali saja) ..."
New-Item -ItemType Directory -Force -Path dist\VoiceType\_models | Out-Null
$env:HF_HOME = (Resolve-Path dist\VoiceType\_models).Path
venv\Scripts\python.exe -c "from faster_whisper import WhisperModel; WhisperModel('small', device='cpu', compute_type='int8'); print('whisper_small model siap di cache.')"

Write-Output "Selesai. Hasil build ada di dist\VoiceType\VoiceType.exe"
