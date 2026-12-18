"""Daily usage counters (chunks processed, characters typed, fallback
engine triggers, undos) persisted to a small JSON file next to the
config, so patterns (e.g. "groq fails a lot on Mondays") are visible
without having to read the terminal log."""
import datetime
import json
import os
import sys
import threading

if getattr(sys, "frozen", False):
    _BASE_DIR = os.path.dirname(sys.executable)
else:
    _BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

STATS_PATH = os.path.join(_BASE_DIR, "stats.json")
_lock = threading.Lock()


def _today_key() -> str:
    return datetime.date.today().isoformat()


def _load() -> dict:
    try:
        with open(STATS_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}


def _save(data: dict) -> None:
    try:
        with open(STATS_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except OSError:
        pass


def record(key: str, amount: int = 1) -> None:
    with _lock:
        data = _load()
        day = data.setdefault(_today_key(), {})
        day[key] = day.get(key, 0) + amount
        _save(data)


def get_today_summary() -> str:
    data = _load()
    day = data.get(_today_key(), {})
    return (
        f"Statistik hari ini ({_today_key()}):\n"
        f"- Chunk diproses: {day.get('chunks', 0)}\n"
        f"- Kata diketik: {day.get('words_typed', 0)}\n"
        f"- Karakter diketik: {day.get('chars_typed', 0)}\n"
        f"- Fallback engine terjadi: {day.get('fallback_count', 0)}\n"
        f"- Undo dipakai: {day.get('undo_count', 0)}"
    )


def get_today_stats() -> dict:
    """Returns today's raw counters (chunks, words_typed, chars_typed,
    fallback_count, undo_count), defaulting missing ones to 0 - for the
    gain window's live mini-summary."""
    data = _load()
    day = data.get(_today_key(), {})
    return {
        "chunks": day.get("chunks", 0),
        "words_typed": day.get("words_typed", 0),
        "chars_typed": day.get("chars_typed", 0),
        "fallback_count": day.get("fallback_count", 0),
        "undo_count": day.get("undo_count", 0),
    }
