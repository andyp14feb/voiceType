import os
import re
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
    cfg.setdefault("openai_api_key", "")
    cfg.setdefault("openai_model", "whisper-1")
    cfg.setdefault("openai_compat_url", "")
    cfg.setdefault("openai_compat_api_key", "")
    cfg.setdefault("openai_compat_model", "")
    cfg.setdefault("language", "id")
    cfg.setdefault("hotkey", "<ctrl>+<alt>+v")
    cfg.setdefault("undo_hotkey", "<ctrl>+<alt>+z")
    cfg.setdefault("push_to_talk_key", None)
    cfg.setdefault("push_to_talk_mouse_button", None)
    cfg.setdefault("input_device", None)
    cfg.setdefault("voice_commands", {})
    cfg.setdefault("vocabulary", [])
    cfg.setdefault("custom_models", [])
    cfg.setdefault("history_retention_days", 7)
    cfg.setdefault("vad_threshold", 0.002)
    cfg.setdefault("min_speech_rms", 0.0015)
    cfg.setdefault("chunk_silence_timeout", 0.45)
    cfg.setdefault("chunk_max_seconds", 8.0)
    cfg.setdefault("whisper_gpu_compute_type", "float16")
    cfg.setdefault("auto_calibrate_mic", True)
    cfg.setdefault("show_gain_window", True)
    cfg.setdefault("convert_number_words", True)
    cfg.setdefault("remove_stutter_words", True)
    cfg.setdefault("newline_between_sessions", True)
    cfg.setdefault("log_transcripts", True)
    cfg.setdefault("log_view_lines", 100)
    cfg.setdefault("log_max_lines", 30_000)
    cfg.setdefault("log_keep_lines", 10_000)
    cfg.setdefault("ui_language", "id")  # "id" | "en" - settings window UI language
    cfg.setdefault("idle_timeout_seconds", 60.0)
    cfg.setdefault("llm_mode", "original")  # "original" | "autocorrect" | "paraphrase"
    cfg.setdefault("dictation_output_mode", "direct_typing")  # "direct_typing" | "caption_only" | "clipboard"
    cfg.setdefault(
        "llm_paraphrase_prompt",
        "Parafrase teks berikut agar lebih rapi dan natural, tanpa mengubah "
        "makna, dan balas HANYA dengan hasil parafrasenya (tanpa penjelasan "
        "tambahan):",
    )
    return cfg


def _format_yaml_scalar(value) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    text = str(value)
    # Quote if it needs it (has special YAML chars or would parse as another type).
    # Quoted by hand (not yaml.safe_dump) because safe_dump can append a
    # stray "...\n" document-end marker for some plain scalars, corrupting
    # the single-line replacement this function is used for.
    if (
        text == ""
        or any(c in text for c in ':#"\'{}[],&*!|>%@`?')
        or text[0] in "-?:"
        or text.strip() != text
    ):
        escaped = text.replace("\\", "\\\\").replace('"', '\\"')
        return f'"{escaped}"'
    return text


def update_config_value(key: str, value, path: str = DEFAULT_CONFIG_PATH) -> None:
    """Rewrites a single top-level `key: value` line in config.yaml in place,
    preserving comments and everything else in the file. Only touches a
    line that starts at column 0 with `key:` (so nested keys like ones
    under voice_commands are left untouched)."""
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()

    new_line = f"{key}: {_format_yaml_scalar(value)}"
    pattern = re.compile(rf"^{re.escape(key)}:.*$", re.MULTILINE)

    if pattern.search(text):
        text = pattern.sub(new_line, text, count=1)
    else:
        text = text.rstrip("\n") + f"\n{new_line}\n"

    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def update_list_value(key: str, items: list, path: str = DEFAULT_CONFIG_PATH) -> None:
    """Rewrites a whole `key:` YAML list-of-scalars block in place (same
    block-replace approach as update_voice_commands, but for a plain list
    of strings like `vocabulary` or `custom_models` instead of a
    phrase->action mapping)."""
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()

    if items:
        lines = [f"{key}:"] + [f"  - {_format_yaml_scalar(item)}" for item in items]
    else:
        lines = [f"{key}: []"]
    block = "\n".join(lines) + "\n"

    pattern = re.compile(rf"^{re.escape(key)}:.*?(?=^\S|\Z)", re.MULTILINE | re.DOTALL)
    if pattern.search(text):
        text = pattern.sub(block, text, count=1)
    else:
        text = text.rstrip("\n") + f"\n{block}"

    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def update_voice_commands(mapping: dict, path: str = DEFAULT_CONFIG_PATH) -> None:
    """Rewrites the whole `voice_commands:` block (phrase -> action) in
    config.yaml in place. Any per-entry comments inside the old block are
    not preserved (the block is fully regenerated), but the rest of the
    file is left untouched."""
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()

    lines = ["voice_commands:"]
    for phrase, action in mapping.items():
        lines.append(f"  {_format_yaml_scalar(phrase)}: {_format_yaml_scalar(action)}")
    block = "\n".join(lines) + "\n"

    # Match the voice_commands: line plus every following line that is
    # blank or indented (i.e. still part of the block), up to the next
    # top-level key or end of file.
    pattern = re.compile(r"^voice_commands:.*?(?=^\S|\Z)", re.MULTILINE | re.DOTALL)

    if pattern.search(text):
        text = pattern.sub(block, text, count=1)
    else:
        text = text.rstrip("\n") + f"\n{block}"

    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
