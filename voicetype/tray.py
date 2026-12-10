"""System tray icon showing listening status, with a menu to quit."""
import threading
from PIL import Image, ImageDraw
import pystray


def _make_icon(color: str) -> Image.Image:
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse((8, 8, 56, 56), fill=color)
    return img


class TrayApp:
    def __init__(self, on_quit):
        self._on_quit = on_quit
        self._icon = pystray.Icon(
            "VoiceType",
            icon=_make_icon("gray"),
            title="VoiceType - Tidak mendengarkan",
            menu=pystray.Menu(
                pystray.MenuItem("VoiceType", None, enabled=False),
                pystray.MenuItem("Keluar", self._quit),
            ),
        )

    def _quit(self, *_):
        self._on_quit()
        self._icon.stop()

    def set_listening(self, is_listening: bool):
        self._icon.icon = _make_icon("red" if is_listening else "gray")
        self._icon.title = "VoiceType - Mendengarkan" if is_listening else "VoiceType - Tidak mendengarkan"

    def run_in_background(self):
        thread = threading.Thread(target=self._icon.run, daemon=True)
        thread.start()
        return thread
