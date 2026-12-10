import os
import yaml

DEFAULT_CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config.yaml")


def load_config(path: str = DEFAULT_CONFIG_PATH) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f) or {}

    cfg.setdefault("engine", "whisper_small")
    cfg.setdefault("groq_api_key", "")
    cfg.setdefault("language", "id")
    cfg.setdefault("hotkey", "<ctrl>+<alt>+v")
    cfg.setdefault("input_device", None)
    cfg.setdefault("voice_commands", {})
    return cfg
