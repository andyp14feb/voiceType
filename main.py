"""VoiceType - voice-driven keyboard replacement.

Push-to-talk: press the hotkey (default Ctrl+Alt+V) to start recording,
press it again to stop and immediately type out what you said. While
recording there is no auto-cutoff on silence, so pauses to think never
truncate your sentence - you decide exactly when you're done by pressing
the hotkey again. Say the configured voice commands (e.g. "EO") anywhere
in your sentence to trigger Enter or other keys instead of typing them
literally.
"""
import sys
import threading

from pynput import keyboard

from voicetype.config import load_config
from voicetype.engines import build_engine
from voicetype.audio import Recorder
from voicetype.commands import parse
from voicetype.typer import execute
from voicetype.tray import TrayApp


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

    def toggle_listening(self):
        with self._lock:
            if self.is_recording:
                self._stop_and_transcribe()
            else:
                self._start_recording()

    def _start_recording(self):
        self.is_recording = True
        self.tray.set_listening(True)
        self.recorder.start()
        print("[VoiceType] Merekam... (tekan hotkey lagi kalau sudah selesai bicara)")

    def _stop_and_transcribe(self):
        self.is_recording = False
        self.tray.set_listening(False)
        result = self.recorder.stop()
        print("[VoiceType] Berhenti merekam, memproses...")

        if result is None:
            print("[VoiceType] Tidak ada audio terekam.")
            return

        # Transcribe off the hotkey-callback thread so the hotkey listener
        # stays responsive and a new recording can start right away.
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
        print(f"[VoiceType] Siap. Tekan {hotkey_str} untuk mulai, tekan lagi untuk berhenti & ketik.")
        self._print_voice_commands()

        with keyboard.GlobalHotKeys({hotkey_str: self.toggle_listening}):
            threading.Event().wait()  # block forever; hotkey + tray threads do the work

    def _print_voice_commands(self):
        commands = self.cfg.get("voice_commands", {})
        if not commands:
            return
        print("[VoiceType] Kata kode suara yang bisa diucapkan:")
        for phrase, action in commands.items():
            print(f"    '{phrase}' -> {action}")


if __name__ == "__main__":
    config = load_config()
    app = VoiceTypeApp(config)
    app.run()
