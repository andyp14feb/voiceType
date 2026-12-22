"""App version + build info, shown in the tray's "Tentang..." dialog.

Versioning: X.Y.Z, X.Y bumped manually here for a real release (Y for a
new user-facing feature, X for a breaking change - rare), but Z (patch)
is never hand-edited: it's always the project's total git commit count,
so it increases by itself with every commit, with no separate bump step
to forget. Running from source computes it live via `git`; a frozen
build has no .git to ask, so build.ps1 bakes the computed value into
build_info.txt at build time and this just reads it back from there.
"""
import os
import subprocess
import sys

MAJOR_MINOR = "1.1"

if getattr(sys, "frozen", False):
    _BASE_DIR = os.path.dirname(sys.executable)
else:
    _BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_BUILD_INFO_PATH = os.path.join(_BASE_DIR, "build_info.txt")


def _read_build_info() -> dict:
    info = {}
    try:
        with open(_BUILD_INFO_PATH, "r", encoding="utf-8") as f:
            for line in f:
                if ":" in line:
                    key, _, value = line.partition(":")
                    info[key.strip().lower()] = value.strip()
    except OSError:
        pass
    return info


def _git_commit_count() -> str:
    """Tries twice (a transient file lock from antivirus/indexer can make
    `git` fail once) before giving up - and when it does give up, prints
    why instead of silently handing back "0-dev", so a bad version isn't
    baked into a build with no trace of the cause in the build log."""
    last_error = None
    for _attempt in range(2):
        try:
            result = subprocess.run(
                ["git", "rev-list", "--count", "HEAD"],
                cwd=_BASE_DIR, capture_output=True, text=True, timeout=5,
            )
            if result.returncode == 0:
                return result.stdout.strip()
            last_error = f"git exited {result.returncode}: {result.stderr.strip()}"
        except (OSError, subprocess.SubprocessError) as e:
            last_error = str(e)
    print(f"[version.py] gagal menghitung jumlah commit git, pakai '0-dev': {last_error}", file=sys.stderr)
    return "0-dev"


def _compute_version() -> str:
    if getattr(sys, "frozen", False):
        # No .git next to a frozen .exe - build.ps1 already computed and
        # stamped the full version into build_info.txt at build time.
        version = _read_build_info().get("version")
        return version or f"{MAJOR_MINOR}.0-unknown"
    return f"{MAJOR_MINOR}.{_git_commit_count()}"


VERSION = _compute_version()


def get_build_date() -> str:
    return _read_build_info().get("date", "development build (jalan dari source, bukan .exe)")


def get_build_commit() -> str:
    return _read_build_info().get("commit", "-")


def get_about_text() -> str:
    return (
        f"VoiceType v{VERSION}\n"
        f"Build: {get_build_date()}\n"
        f"Commit: {get_build_commit()}"
    )
