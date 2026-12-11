"""Small floating, borderless, always-on-top window showing a live mic
level (VU-meter style bar) while a listening session is active. Runs as a
Toplevel of the app's single persistent Tk root - see main.py's notes on
why all Tk calls must happen on that one thread."""
import tkinter as tk

_WIDTH = 220
_HEIGHT = 46
_POLL_MS = 80


def open_gain_window(parent_root: tk.Tk, get_level, get_threshold):
    """get_level() and get_threshold() are zero-arg callables returning
    the current RMS level and the vad_threshold to compare it against.
    Returns the Toplevel; call close_gain_window(top) to tear it down."""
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
    canvas.create_text(8, 8, anchor="nw", text="VoiceType - Mendengarkan", fill="#cccccc", font=("Segoe UI", 8))

    bar_x0, bar_y0, bar_x1, bar_y1 = 8, 24, _WIDTH - 8, _HEIGHT - 8
    canvas.create_rectangle(bar_x0, bar_y0, bar_x1, bar_y1, outline="#555555")
    level_bar = canvas.create_rectangle(bar_x0, bar_y0, bar_x0, bar_y1, outline="", fill="#3ba55d")
    threshold_line = canvas.create_line(bar_x0, bar_y0, bar_x0, bar_y1, fill="#e0a030", width=2)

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

        # Scale so the vad_threshold sits at 40% of the bar - gives
        # headroom to see louder speech without the bar maxing out
        # immediately on every utterance.
        max_shown = threshold / 0.4
        frac = min(1.0, level / max_shown) if max_shown > 0 else 0.0
        bar_width = bar_x1 - bar_x0
        fill_x = bar_x0 + bar_width * frac
        color = "#e05b5b" if level >= threshold else "#3ba55d"

        canvas.coords(level_bar, bar_x0, bar_y0, fill_x, bar_y1)
        canvas.itemconfig(level_bar, fill=color)

        threshold_x = bar_x0 + bar_width * 0.4
        canvas.coords(threshold_line, threshold_x, bar_y0, threshold_x, bar_y1)

        top.after(_POLL_MS, poll)

    top._gain_state = state  # so close_gain_window can stop the poll loop
    top.after(0, poll)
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
