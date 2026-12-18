"""Shared app log: every `log()` call both prints to the console (same as
before) and appends to logs/app.log, so problems can be reviewed later
from the tray ("Lihat log...") without having needed to watch the
terminal live. Same base-dir convention as transcript_log.py.

Rotation: once the file passes `_max_lines`, it's trimmed back down to
its last `_keep_lines` lines (default 30k -> 10k) so it never grows
unbounded. The line count is tracked in memory (seeded once from the
file) rather than recounted on every call, so logging stays cheap."""
import datetime
import os
import sys
import threading

if getattr(sys, "frozen", False):
    _BASE_DIR = os.path.dirname(sys.executable)
else:
    _BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

LOG_PATH = os.path.join(_BASE_DIR, "logs", "app.log")

_max_lines = 30_000
_keep_lines = 10_000
_line_count = None  # lazily seeded from the file on first use
_lock = threading.Lock()


def configure_rotation(max_lines: int, keep_lines: int) -> None:
    """Call once at startup with the user's configured thresholds
    (log_max_lines / log_keep_lines in config.yaml)."""
    global _max_lines, _keep_lines
    if max_lines and max_lines > 0:
        _max_lines = int(max_lines)
    if keep_lines and keep_lines > 0:
        _keep_lines = int(keep_lines)


def _seed_line_count() -> int:
    try:
        with open(LOG_PATH, "r", encoding="utf-8") as f:
            return sum(1 for _ in f)
    except OSError:
        return 0


def _rotate_if_needed() -> None:
    global _line_count
    if _line_count is None or _line_count <= _max_lines:
        return
    try:
        with open(LOG_PATH, "r", encoding="utf-8") as f:
            lines = f.readlines()
        kept = lines[-_keep_lines:]
        with open(LOG_PATH, "w", encoding="utf-8") as f:
            f.writelines(kept)
        _line_count = len(kept)
    except OSError:
        pass  # leave it as-is - rotation failing is not worth crashing over


def log(message: str) -> None:
    print(message)
    global _line_count
    try:
        os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with _lock:
            if _line_count is None:
                _line_count = _seed_line_count()
            with open(LOG_PATH, "a", encoding="utf-8") as f:
                f.write(f"{timestamp} | {message}\n")
            _line_count += 1
            if _line_count > _max_lines:
                _rotate_if_needed()
    except OSError:
        pass  # logging must never crash the app


def read_last_lines(n: int = 100) -> str:
    """Returns the last `n` lines of the log file as a single string
    (oldest first), or a placeholder message if the file doesn't exist
    yet or n isn't usable."""
    try:
        n = max(1, int(n))
    except (TypeError, ValueError):
        n = 100

    try:
        with open(LOG_PATH, "r", encoding="utf-8") as f:
            lines = f.readlines()
    except OSError:
        return "(belum ada log)"

    return "".join(lines[-n:]) or "(log masih kosong)"
