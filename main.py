"""VoiceType - voice-driven keyboard replacement.

Two ways to control recording:
1. Toggle: press the hotkey (default Ctrl+Alt+V) to start, press it again
   to stop and transcribe.
2. Hold (walkie-talkie style): hold down a key (default: Space) and/or the
   left mouse button - recording runs only while held, and stops the
   instant you release it.

While recording there is no auto-cutoff on silence, so pauses to think
never truncate your sentence. Say the configured voice commands (e.g.
"EO") anywhere in your sentence to trigger Enter or other keys instead of
typing them literally.
"""
import sys
import threading

from pynput import keyboard, mouse

from voicetype.config import load_config
from voicetype.engines import build_engine
from voicetype.audio import Recorder
from voicetype.commands import parse
from voicetype.typer import execute
from voicetype.tray import TrayApp

_MOUSE_BUTTONS = {
    "left": mouse.Button.left,
    "right": mouse.Button.right,
    "middle": mouse.Button.middle,
}


class VoiceTypeApp:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.is_recording = False
        self._lock = threading.Lock()

        print(f"[VoiceType] Memuat engine: {cfg['engine']} ...")
        self.engine = build_engine(cfg)
        print("[VoiceType] Engine siap.")

        self.recorder = Recorder(device=cfg.get("input_device"))
        self.tray = TrayApp(on_quit=self._quit)

    # ---- toggle mode (hotkey) ----

    def toggle_listening(self):
        with self._lock:
            if self.is_recording:
                self._stop_and_transcribe()
            else:
                self._start_recording()

    # ---- hold mode (walkie-talkie) ----

    def _on_hold_key_press(self, key):
        hold_key = self.cfg.get("push_to_talk_key")
        if hold_key and _key_matches(key, hold_key):
            with self._lock:
                if not self.is_recording:
                    self._start_recording()

    def _on_hold_key_release(self, key):
        hold_key = self.cfg.get("push_to_talk_key")
        if hold_key and _key_matches(key, hold_key):
            with self._lock:
                if self.is_recording:
                    self._stop_and_transcribe()

    def _on_mouse_click(self, x, y, button, pressed):
        hold_button_name = self.cfg.get("push_to_talk_mouse_button")
        if not hold_button_name:
            return
        target = _MOUSE_BUTTONS.get(hold_button_name.lower())
        if button != target:
            return
        with self._lock:
            if pressed and not self.is_recording:
                self._start_recording()
            elif not pressed and self.is_recording:
                self._stop_and_transcribe()

    # ---- shared recording logic ----

    def _start_recording(self):
        self.is_recording = True
        self.tray.set_listening(True)
        self.recorder.start()
        print("[VoiceType] Merekam...")

    def _stop_and_transcribe(self):
        self.is_recording = False
        self.tray.set_listening(False)
        result = self.recorder.stop()
        print("[VoiceType] Berhenti merekam, memproses...")

        if result is None:
            print("[VoiceType] Tidak ada audio terekam.")
            return

        # Transcribe off the caller's thread so hotkey/hold listeners stay
        # responsive and a new recording can start right away.
        threading.Thread(target=self._process, args=result, daemon=True).start()

    def _process(self, audio, sample_rate):
        try:
            text = self.engine.transcribe(audio, sample_rate)
        except Exception as e:
            print(f"[VoiceType] Error transkripsi: {e}")
            return

        if not text:
            print("[VoiceType] (tidak ada suara terdeteksi)")
            return

        print(f"[VoiceType] Dengar: {text!r}")
        tokens = parse(text, self.cfg.get("voice_commands", {}))
        execute(tokens)

    def _quit(self):
        if self.is_recording:
            self.recorder.stop()
        sys.exit(0)

    def run(self):
        self.tray.run_in_background()

        hotkey_str = self.cfg.get("hotkey", "<ctrl>+<alt>+v")
        hold_key = self.cfg.get("push_to_talk_key")
        hold_button = self.cfg.get("push_to_talk_mouse_button")

        print(f"[VoiceType] Siap. Tekan {hotkey_str} untuk toggle mulai/berhenti & ketik.")
        if hold_key:
            print(f"[VoiceType] Atau TAHAN tombol '{hold_key}' untuk bicara (lepas = selesai).")
        if hold_button:
            print(f"[VoiceType] Atau TAHAN klik '{hold_button}' mouse untuk bicara (lepas = selesai).")
        self._print_voice_commands()

        mouse_listener = mouse.Listener(on_click=self._on_mouse_click)
        mouse_listener.start()

        hold_listener = keyboard.Listener(
            on_press=self._on_hold_key_press,
            on_release=self._on_hold_key_release,
        )
        hold_listener.start()

        with keyboard.GlobalHotKeys({hotkey_str: self.toggle_listening}):
            threading.Event().wait()  # block forever; hotkey + hold + tray threads do the work

    def _print_voice_commands(self):
        commands = self.cfg.get("voice_commands", {})
        if not commands:
            return
        print("[VoiceType] Kata kode suara yang bisa diucapkan:")
        for phrase, action in commands.items():
            print(f"    '{phrase}' -> {action}")


def _key_matches(key, name: str) -> bool:
    """name is a simple key name like 'space', 'f9', or a single character."""
    name = name.strip().lower()
    try:
        char = key.char
    except AttributeError:
        char = None
    if char is not None:
        return char.lower() == name
    key_name = getattr(key, "name", None)
    return key_name == name


def _show_fatal_error(message: str):
    print(f"[VoiceType] FATAL: {message}")
    if sys.platform == "win32" and getattr(sys, "frozen", False):
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, message, "VoiceType - Error", 0x10)


if __name__ == "__main__":
    try:
        config = load_config()
        app = VoiceTypeApp(config)
        app.run()
    except Exception as e:
        _show_fatal_error(str(e))
        sys.exit(1)
