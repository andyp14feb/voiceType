import os
import sys
import yaml

if getattr(sys, "frozen", False):
    # Running as a PyInstaller-built .exe: config.yaml lives next to the .exe.
    _BASE_DIR = os.path.dirname(sys.executable)
else:
    _BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DEFAULT_CONFIG_PATH = os.path.join(_BASE_DIR, "config.yaml")


def load_config(path: str = DEFAULT_CONFIG_PATH) -> dict:
    try:
        with open(path, "r", encoding="utf-8") as f:
            cfg = yaml.safe_load(f) or {}
    except FileNotFoundError:
        raise FileNotFoundError(
            f"config.yaml tidak ditemukan di {path!r}. "
            "Copy config_sample.yaml jadi config.yaml di folder yang sama, lalu isi groq_api_key kamu."
        ) from None

    cfg.setdefault("engine", "whisper_small")
    cfg.setdefault("groq_api_key", "")
    cfg.setdefault("language", "id")
    cfg.setdefault("hotkey", "<ctrl>+<alt>+v")
    cfg.setdefault("push_to_talk_key", None)
    cfg.setdefault("push_to_talk_mouse_button", None)
    cfg.setdefault("input_device", None)
    cfg.setdefault("voice_commands", {})
    return cfg
