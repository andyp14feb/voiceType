"""Optional append-only log of every transcribed chunk, so a bad
transcription can be reviewed later without having to watch the
terminal in real time. Off by default consideration: this logs actual
speech content, so it's opt-out (on by default, matches the terminal
output that was already visible) rather than opt-in - see config.py's
`log_transcripts`."""
import datetime
import os
import sys

if getattr(sys, "frozen", False):
    _BASE_DIR = os.path.dirname(sys.executable)
else:
    _BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

LOG_PATH = os.path.join(_BASE_DIR, "logs", "transcript.log")


def log_transcript(text: str, engine: str, duration: float, elapsed: float) -> None:
    try:
        os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = f"{timestamp} | engine={engine} | {duration:.2f}s audio, {elapsed:.2f}s transkripsi | {text!r}\n"
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(line)
    except OSError as e:
        print(f"[VoiceType] Gagal menulis log transkrip: {e}")
