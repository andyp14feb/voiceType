"""System tray icon: shows listening status, lets you switch engine, and
opens the settings window. Right-click for the menu."""
import os
import sys
import threading
from PIL import Image, ImageDraw
import pystray

from .version import VERSION

ENGINE_LABELS = {
    "whisper_small": "Whisper Small (offline, cepat)",
    "whisper_medium": "Whisper Medium (offline, lebih akurat)",
    "whisper_large_gpu": "Whisper Large-v3-turbo (offline, GPU NVIDIA)",
    "groq": "Groq Cloud (online, tercepat)",
    "openai": "OpenAI Whisper (online, berbayar)",
    "openai_compatible": "OpenAI-compatible (custom URL)",
}

# Same base-dir pattern as config.py/version.py: next to the .exe when
# frozen, project root when running from source. build.ps1 copies
# icon.ico there directly (not via PyInstaller --add-data) so this
# matches where config.yaml/build_info.txt already live.
if getattr(sys, "frozen", False):
    _BASE_DIR = os.path.dirname(sys.executable)
else:
    _BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_ICON_PATH = os.path.join(_BASE_DIR, "voicetype", "icon.ico")

_STATUS_COLORS = {
    "gray": (140, 140, 140, 255),
    "red": (220, 40, 40, 255),
    "orange": (255, 150, 0, 255),
}


def _load_base_icon() -> Image.Image:
    try:
        img = Image.open(_ICON_PATH).convert("RGBA")
        if img.size != (64, 64):
            img = img.resize((64, 64), Image.LANCZOS)
        return img
    except OSError:
        # Fallback so a missing icon.ico (e.g. a dev checkout that hasn't
        # run build.ps1) doesn't crash the tray - a plain gray circle.
        img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        ImageDraw.Draw(img).ellipse((8, 8, 56, 56), fill=(150, 150, 150, 255))
        return img


def _make_icon(color: str) -> Image.Image:
    """App icon with a small status-colored dot badged in the corner."""
    img = _load_base_icon().copy()
    draw = ImageDraw.Draw(img)
    badge = _STATUS_COLORS.get(color, _STATUS_COLORS["gray"])
    draw.ellipse((42, 42, 62, 62), fill=badge, outline=(255, 255, 255, 255), width=2)
    return img


class TrayApp:
    def __init__(self, on_quit, on_switch_engine, get_current_engine, on_open_settings, on_show_stats=None, on_show_about=None, on_compare_last_chunk=None, on_show_log=None):
        self._on_quit = on_quit
        self._on_switch_engine = on_switch_engine
        self._get_current_engine = get_current_engine
        self._on_open_settings = on_open_settings
        self._on_show_stats = on_show_stats
        self._on_show_about = on_show_about
        self._on_compare_last_chunk = on_compare_last_chunk
        self._on_show_log = on_show_log

        engine_items = [
            pystray.MenuItem(
                label,
                self._make_engine_handler(name),
                checked=self._make_engine_checker(name),
                radio=True,
            )
            for name, label in ENGINE_LABELS.items()
        ]

        self._is_listening = False
        self._fallback_engine = None  # set to an engine name while a fallback is active

        self._icon = pystray.Icon(
            "VoiceType",
            icon=_make_icon("gray"),
            title="VoiceType - Tidak mendengarkan",
            menu=pystray.Menu(
                pystray.MenuItem(f"VoiceType v{VERSION}", None, enabled=False),
                pystray.MenuItem("Engine", pystray.Menu(*engine_items)),
                pystray.MenuItem("Settings...", self._open_settings),
                pystray.MenuItem("Statistik hari ini...", self._show_stats),
                pystray.MenuItem("Bandingkan chunk terakhir...", self._compare_last_chunk),
                pystray.MenuItem("Lihat log...", self._show_log),
                pystray.MenuItem("Tentang...", self._show_about),
                pystray.MenuItem("Keluar", self._quit),
            ),
        )

    def _make_engine_handler(self, name):
        def handler(icon, item):
            self._on_switch_engine(name)
        return handler

    def _make_engine_checker(self, name):
        def checker(item):
            return self._get_current_engine() == name
        return checker

    def _open_settings(self, icon, item):
        self._on_open_settings()

    def _show_stats(self, icon, item):
        if self._on_show_stats:
            self._on_show_stats()

    def _show_about(self, icon, item):
        if self._on_show_about:
            self._on_show_about()

    def _compare_last_chunk(self, icon, item):
        if self._on_compare_last_chunk:
            self._on_compare_last_chunk()

    def _show_log(self, icon, item):
        if self._on_show_log:
            self._on_show_log()

    def _quit(self, *_):
        self._on_quit()
        self._icon.stop()

    def set_listening(self, is_listening: bool):
        self._is_listening = is_listening
        self._refresh()

    def set_fallback(self, engine_name: str | None):
        """Call with an engine name while an automatic fallback is active
        (shows an orange icon + reminder in the tooltip), or None once
        back on the preferred engine."""
        self._fallback_engine = engine_name
        self._refresh()

    def _refresh(self):
        if self._is_listening:
            color = "red"
        elif self._fallback_engine:
            color = "orange"
        else:
            color = "gray"
        self._icon.icon = _make_icon(color)

        title = "VoiceType - " + ("Mendengarkan" if self._is_listening else "Tidak mendengarkan")
        if self._fallback_engine:
            title += f" (fallback: {self._fallback_engine})"
        self._icon.title = title

    def set_status(self, text: str):
        self._icon.title = f"VoiceType - {text}"

    def run_in_background(self):
        thread = threading.Thread(target=self._icon.run, daemon=True)
        thread.start()
        return thread
