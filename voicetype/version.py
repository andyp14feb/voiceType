"""App version + build date, shown in the tray's "Tentang..." dialog.
build.ps1 writes build_info.txt next to the .exe with the actual build
timestamp; running from source (no such file) just shows "development
build" instead of a stale/misleading date."""
import os
import sys

VERSION = "1.1.0"

if getattr(sys, "frozen", False):
    _BASE_DIR = os.path.dirname(sys.executable)
else:
    _BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_BUILD_INFO_PATH = os.path.join(_BASE_DIR, "build_info.txt")


def get_build_date() -> str:
    try:
        with open(_BUILD_INFO_PATH, "r", encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return "development build (jalan dari source, bukan .exe)"


def get_about_text() -> str:
    return f"VoiceType v{VERSION}\nBuild: {get_build_date()}"
