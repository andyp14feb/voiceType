"""Dictation history: every finished chunk's final text (after
cleanup/LLM, same text that got typed/captioned), kept for a configurable
number of days so you can find and reuse something you said earlier -
separate from transcript_log.py's raw append-only ASR log, which exists
for debugging transcription quality rather than for browsing/searching
what you actually dictated.

Stored as JSON Lines (one compact JSON object per line) rather than
SQLite - this file is read/written by a single process, never queried
with SQL, and rarely grows past a few thousand short lines, so a
database adds dependency weight without buying anything here."""
import datetime
import json
import os
import sys
import uuid

if getattr(sys, "frozen", False):
    _BASE_DIR = os.path.dirname(sys.executable)
else:
    _BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

HISTORY_PATH = os.path.join(_BASE_DIR, "logs", "history.jsonl")

DEFAULT_RETENTION_DAYS = 7


def add_entry(text: str, engine: str, duration: float, elapsed: float, retention_days: float = DEFAULT_RETENTION_DAYS) -> None:
    if not text:
        return
    entry = {
        "id": uuid.uuid4().hex,
        "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
        "text": text,
        "engine": engine,
        "duration": round(duration, 2),
        "elapsed": round(elapsed, 2),
    }
    try:
        os.makedirs(os.path.dirname(HISTORY_PATH), exist_ok=True)
        with open(HISTORY_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError:
        return
    if retention_days and retention_days > 0:
        _prune(retention_days)


def load_entries(query: str = "", limit: int = 500) -> list:
    """Most recent first. `query` (optional, case-insensitive substring)
    filters by text before limit is applied."""
    entries = []
    try:
        with open(HISTORY_PATH, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    entries.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    except OSError:
        return []
    entries.reverse()
    if query:
        q = query.lower()
        entries = [e for e in entries if q in e.get("text", "").lower()]
    return entries[:limit]


def delete_entry(entry_id: str) -> None:
    """Removes the single entry with this id - a random uuid4 assigned at
    write time (not the timestamp: two chunks can finish within the same
    second, and matching on that would delete every entry sharing it,
    not just the one selected)."""
    entries = []
    try:
        with open(HISTORY_PATH, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if entry.get("id") != entry_id:
                    entries.append(entry)
    except OSError:
        return
    _rewrite(entries)


def clear_all() -> None:
    _rewrite([])


def _prune(retention_days: float) -> None:
    cutoff = datetime.datetime.now() - datetime.timedelta(days=retention_days)
    entries = []
    try:
        with open(HISTORY_PATH, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    entry = json.loads(line)
                    ts = datetime.datetime.fromisoformat(entry["timestamp"])
                except (json.JSONDecodeError, KeyError, ValueError):
                    continue
                if ts >= cutoff:
                    entries.append(entry)
    except OSError:
        return
    _rewrite(entries)


def _rewrite(entries: list) -> None:
    try:
        os.makedirs(os.path.dirname(HISTORY_PATH), exist_ok=True)
        with open(HISTORY_PATH, "w", encoding="utf-8") as f:
            for entry in entries:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError:
        pass
