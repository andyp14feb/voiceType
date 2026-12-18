"""Small floating, borderless, always-on-top window shown while a
listening session is active. Shows a vertical mic-level gauge (bottom =
too quiet, middle = ideal, top = too loud - mirrors a real VU meter)
plus a quick stats readout (words/uses today and the active engine).
Runs as a Toplevel of the app's single persistent Tk root - see
main.py's notes on why all Tk calls must happen on that one thread."""
import tkinter as tk

_WIDTH = 150
_HEIGHT = 240
_POLL_MS = 80
_STATS_POLL_MS = 1000

_RED = "#e05b5b"
_YELLOW = "#e0c030"
_GREEN = "#3ba55d"

# Zone boundaries as multiples of vad_threshold, from quietest to
# loudest: below `threshold` is too quiet to be reliably detected as
# speech; above `~9x threshold` risks clipping/distortion. Everything
# in between is shown as a 5-band gauge: red / yellow / green / yellow
# / red, so both "too soft" and "too loud" are visually obvious - both
# can hurt transcription accuracy.
_ZONES = [
    (0.0, 1.0, _RED, "Terlalu pelan"),
    (1.0, 3.0, _YELLOW, "Agak pelan"),
    (3.0, 6.0, _GREEN, "Ideal"),
    (6.0, 9.0, _YELLOW, "Agak keras"),
    (9.0, float("inf"), _RED, "Terlalu keras"),
]
_MAX_SHOWN_MULTIPLE = 10.0  # top of the bar = this many x threshold


def _zone_for(multiple: float):
    for lo, hi, color, label in _ZONES:
        if lo <= multiple < hi:
            return color, label
    return _ZONES[-1][2], _ZONES[-1][3]


def open_gain_window(parent_root: tk.Tk, get_level, get_threshold, get_stats=None, get_engine_name=None):
    """get_level() and get_threshold() are zero-arg callables returning
    the current RMS level and the vad_threshold to scale the gauge's
    zones against. get_stats() (optional) returns today's stats dict
    (see stats.py's get_today_stats) and get_engine_name() (optional)
    returns the active engine's display name - both re-read
    periodically, not every frame. Returns the Toplevel; call
    close_gain_window(top) to tear it down."""
    top = tk.Toplevel(parent_root)
    top.overrideredirect(True)
    top.attributes("-topmost", True)
    try:
        top.attributes("-alpha", 0.88)
    except tk.TclError:
        pass

    screen_w = top.winfo_screenwidth()
    screen_h = top.winfo_screenheight()
    x = screen_w - _WIDTH - 20
    y = screen_h - _HEIGHT - 60
    top.geometry(f"{_WIDTH}x{_HEIGHT}+{x}+{y}")

    canvas = tk.Canvas(top, width=_WIDTH, height=_HEIGHT, bg="#202020", highlightthickness=0)
    canvas.pack(fill="both", expand=True)
    canvas.create_text(8, 8, anchor="nw", text="VoiceType", fill="#cccccc", font=("Segoe UI", 8))

    status_text = canvas.create_text(
        8, 22, anchor="nw", text="", fill=_GREEN, font=("Segoe UI", 8, "bold"),
    )

    # ---- Vertical gauge: bottom = too quiet, top = too loud ----
    bar_x0, bar_x1 = 14, 46
    bar_y0, bar_y1 = 42, _HEIGHT - 64  # y0 = top (loud end), y1 = bottom (quiet end)
    bar_height = bar_y1 - bar_y0

    canvas.create_rectangle(bar_x0 - 2, bar_y0 - 2, bar_x1 + 2, bar_y1 + 2, outline="#555555")

    # Static color bands (drawn once - they don't move, only the needle does).
    for lo, hi, color, _label in _ZONES:
        frac_lo = min(1.0, lo / _MAX_SHOWN_MULTIPLE)
        frac_hi = min(1.0, hi / _MAX_SHOWN_MULTIPLE)
        # y is inverted: frac 0 (quiet) -> bar_y1 (bottom), frac 1 (loud) -> bar_y0 (top)
        y_top = bar_y1 - frac_hi * bar_height
        y_bottom = bar_y1 - frac_lo * bar_height
        canvas.create_rectangle(bar_x0, y_top, bar_x1, y_bottom, outline="", fill=color, stipple="gray50")

    needle = canvas.create_rectangle(bar_x0 - 3, bar_y1, bar_x1 + 3, bar_y1, outline="#ffffff", fill="#ffffff")

    stats_text = canvas.create_text(
        bar_x1 + 10, bar_y0, anchor="nw", text="", fill="#9aa0a6", font=("Segoe UI", 8), justify="left",
        width=_WIDTH - (bar_x1 + 18),
    )

    state = {"closed": False}

    def poll():
        if state["closed"]:
            return
        try:
            level = max(0.0, get_level())
            threshold = max(1e-6, get_threshold())
        except Exception:
            top.after(_POLL_MS, poll)
            return

        multiple = level / threshold
        frac = min(1.0, multiple / _MAX_SHOWN_MULTIPLE)
        color, label = _zone_for(multiple)

        needle_y = bar_y1 - frac * bar_height
        canvas.coords(needle, bar_x0 - 3, needle_y - 2, bar_x1 + 3, needle_y + 2)
        canvas.itemconfig(status_text, text=label, fill=color)

        top.after(_POLL_MS, poll)

    def poll_stats():
        if state["closed"]:
            return
        parts = []
        if get_engine_name is not None:
            try:
                parts.append(f"Engine: {get_engine_name()}")
            except Exception:
                pass
        if get_stats is not None:
            try:
                day = get_stats()
                parts.append(f"Kata hari ini:\n{day.get('words_typed', 0)}")
                parts.append(f"Dipakai:\n{day.get('chunks', 0)}x")
            except Exception:
                pass
        canvas.itemconfig(stats_text, text="\n\n".join(parts))
        top.after(_STATS_POLL_MS, poll_stats)

    top._gain_state = state  # so close_gain_window can stop the poll loop
    top.after(0, poll)
    top.after(0, poll_stats)
    return top


def close_gain_window(top):
    if top is None:
        return
    state = getattr(top, "_gain_state", None)
    if state is not None:
        state["closed"] = True
    try:
        top.destroy()
    except tk.TclError:
        pass
