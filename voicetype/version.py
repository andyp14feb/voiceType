"""App version + build info, shown in the tray's "Tentang..." dialog.
build.ps1 writes build_info.txt next to the .exe with the actual build
timestamp and git commit; running from source (no such file) just shows
"development build" instead of a stale/misleading date."""
import os
import sys

VERSION = "1.1.0"

if getattr(sys, "frozen", False):
    _BASE_DIR = os.path.dirname(sys.executable)
else:
    _BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_BUILD_INFO_PATH = os.path.join(_BASE_DIR, "build_info.txt")


def _read_build_info() -> dict:
    info = {}
    try:
        with open(_BUILD_INFO_PATH, "r", encoding="utf-8") as f:
            for line in f:
                if ":" in line:
                    key, _, value = line.partition(":")
                    info[key.strip().lower()] = value.strip()
    except OSError:
        pass
    return info


def get_build_date() -> str:
    info = _read_build_info()
    return info.get("date", "development build (jalan dari source, bukan .exe)")


def get_build_commit() -> str:
    info = _read_build_info()
    return info.get("commit", "-")


def get_about_text() -> str:
    return (
        f"VoiceType v{VERSION}\n"
        f"Build: {get_build_date()}\n"
        f"Commit: {get_build_commit()}"
    )
