# Builds VoiceType.exe into dist\VoiceType\ and copies config files next to it.
# Run from the project root: .\build.ps1

$ErrorActionPreference = "Stop"

venv\Scripts\python.exe -m pip install -r requirements-dev.txt -q

venv\Scripts\python.exe -m PyInstaller `
  --name VoiceType `
  --onedir `
  --windowed `
  --noconfirm `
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

if (Test-Path config.yaml) {
    Copy-Item config.yaml dist\VoiceType\config.yaml -Force
} else {
    Copy-Item config_sample.yaml dist\VoiceType\config.yaml -Force
    Write-Output "config.yaml belum ada, pakai config_sample.yaml sebagai default. Jangan lupa isi groq_api_key di dist\VoiceType\config.yaml"
}
Copy-Item config_sample.yaml dist\VoiceType\config_sample.yaml -Force

Write-Output "Selesai. Hasil build ada di dist\VoiceType\VoiceType.exe"
