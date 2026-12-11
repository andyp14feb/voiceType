"""System tray icon: shows listening status, lets you switch engine, and
opens the settings window. Right-click for the menu."""
import threading
from PIL import Image, ImageDraw
import pystray

ENGINE_LABELS = {
    "whisper_small": "Whisper Small (offline, cepat)",
    "whisper_medium": "Whisper Medium (offline, lebih akurat)",
    "groq": "Groq Cloud (online, tercepat)",
}


def _make_icon(color: str) -> Image.Image:
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse((8, 8, 56, 56), fill=color)
    return img


class TrayApp:
    def __init__(self, on_quit, on_switch_engine, get_current_engine, on_open_settings):
        self._on_quit = on_quit
        self._on_switch_engine = on_switch_engine
        self._get_current_engine = get_current_engine
        self._on_open_settings = on_open_settings

        engine_items = [
            pystray.MenuItem(
                label,
                self._make_engine_handler(name),
                checked=self._make_engine_checker(name),
                radio=True,
            )
            for name, label in ENGINE_LABELS.items()
        ]

        self._icon = pystray.Icon(
            "VoiceType",
            icon=_make_icon("gray"),
            title="VoiceType - Tidak mendengarkan",
            menu=pystray.Menu(
                pystray.MenuItem("VoiceType", None, enabled=False),
                pystray.MenuItem("Engine", pystray.Menu(*engine_items)),
                pystray.MenuItem("Settings...", self._open_settings),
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

    def _quit(self, *_):
        self._on_quit()
        self._icon.stop()

    def set_listening(self, is_listening: bool):
        self._icon.icon = _make_icon("red" if is_listening else "gray")
        self._icon.title = "VoiceType - Mendengarkan" if is_listening else "VoiceType - Tidak mendengarkan"

    def set_status(self, text: str):
        self._icon.title = f"VoiceType - {text}"

    def run_in_background(self):
        thread = threading.Thread(target=self._icon.run, daemon=True)
        thread.start()
        return thread
