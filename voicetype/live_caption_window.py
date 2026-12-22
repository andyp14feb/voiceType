"""Floating "Live Caption" window: shows the dictated text as it's
typed, so you can see it (and catch mistakes) without looking at
wherever it's actually being typed - or, in "caption only"/"clipboard"
output mode, as the only (or main) place the text goes at all. The text
is a normal editable Tk Text widget: you can fix it by hand and use the
Copy button to grab it for pasting elsewhere.

This is the single window for "what's happening while I dictate": a
mic-level gauge, a scrolling waveform history, today's stats/engine,
a "still processing" indicator, and the caption text itself - all in
one place instead of split across separate popups.

Stays open across recording sessions (unlike the old separate gain
window) so text dictated across several start/stop toggles accumulates
here until you close the window yourself - it's meant as a running
scratchpad, not a per-session popup.

Runs as a Toplevel of the app's single persistent Tk root - see
main.py's notes on why all Tk calls must happen on that one thread."""
import collections
import re
import tkinter as tk
from tkinter import ttk

from .commands import Token, TypeText, PressKey
from .i18n import t
from .gain_window import _format_processing, _MAX_SHOWN_MULTIPLE

_WIDTH = 420
_HEIGHT = 280

# ---- Top strip: a narrow vertical gauge (quiet/ideal/loud zones, same
# as the old gain window) next to a scrolling waveform history of the
# same level - together they're the "mic input" visualization. ----
_METER_HEIGHT = 70
_GAUGE_WIDTH = 46
_WAVE_MAX_SAMPLES = 80
_WAVE_MAX_MULTIPLE = 10.0  # top of the meter = this many x vad_threshold
_METER_BG = "#1b1b1b"
_WAVE_BAR_QUIET = "#4a4a4a"
_WAVE_BAR_OK = "#3ba55d"
_WAVE_BAR_LOUD = "#e0c030"

_STATUS_POLL_MS = 1000


def _wave_bar_color(multiple: float) -> str:
    if multiple >= 9.0:
        return _WAVE_BAR_LOUD
    if multiple >= 1.0:
        return _WAVE_BAR_OK
    return _WAVE_BAR_QUIET


def open_live_caption_window(
    parent_root: tk.Tk, on_close=None, get_level=None, get_threshold=None,
    get_stats=None, get_engine_name=None, get_processing=None,
):
    """on_close() (optional) is called when the window is actually
    destroyed (its own close button), so the caller can drop its
    reference instead of holding on to a dead widget.

    get_level()/get_threshold() (optional, zero-arg callables - same
    contract as gain_window.open_gain_window) feed the mic-level gauge
    and scrolling waveform shown above the text. get_stats()/
    get_engine_name()/get_processing() (all optional) feed the status
    line below that (today's stats, active engine, "still processing"
    indicator) - same contract as gain_window.open_gain_window had.
    Omit any of these to leave that part blank."""
    top = tk.Toplevel(parent_root)
    top.title(t("caption_title"))
    top.geometry(f"{_WIDTH}x{_HEIGHT + _METER_HEIGHT}")
    top.attributes("-topmost", True)

    meter_frame = tk.Frame(top, bg=_METER_BG)
    meter_frame.pack(fill="x", side="top")

    gauge_canvas = tk.Canvas(meter_frame, width=_GAUGE_WIDTH, height=_METER_HEIGHT, bg=_METER_BG, highlightthickness=0)
    gauge_canvas.pack(side="left")
    wave_canvas = tk.Canvas(meter_frame, width=_WIDTH - _GAUGE_WIDTH, height=_METER_HEIGHT, bg=_METER_BG, highlightthickness=0)
    wave_canvas.pack(side="left", fill="x", expand=True)

    status_text = tk.Label(
        top, text="", justify="left", anchor="w", bg="#f0f0f0", fg="#333333",
        font=("Segoe UI", 8), padx=8, pady=3,
    )
    status_text.pack(fill="x", side="top")

    text_box = tk.Text(top, wrap="word", undo=True, font=("Segoe UI", 11))
    text_box.pack(fill="both", expand=True, padx=8, pady=(4, 4))

    btn_row = ttk.Frame(top)
    btn_row.pack(fill="x", padx=8, pady=(0, 8))

    def on_copy():
        content = text_box.get("1.0", "end-1c")
        top.clipboard_clear()
        top.clipboard_append(content)

    def on_clear():
        text_box.delete("1.0", "end")

    ttk.Button(btn_row, text=t("caption_copy"), command=on_copy).pack(side="left")
    ttk.Button(btn_row, text=t("caption_clear"), command=on_clear).pack(side="left", padx=(6, 0))

    def _on_destroy(event):
        if event.widget is top and on_close:
            on_close()

    top.bind("<Destroy>", _on_destroy)

    # ---- Vertical gauge (bottom = too quiet, top = too loud) ----
    bar_x0, bar_x1 = 14, 32
    bar_y0, bar_y1 = 6, _METER_HEIGHT - 6
    bar_height = bar_y1 - bar_y0
    gauge_canvas.create_rectangle(bar_x0 - 2, bar_y0 - 2, bar_x1 + 2, bar_y1 + 2, outline="#555555")
    needle = gauge_canvas.create_rectangle(bar_x0 - 3, bar_y1, bar_x1 + 3, bar_y1, outline="#ffffff", fill="#ffffff")

    # ---- Scrolling waveform history, to the right of the gauge ----
    wave_width = _WIDTH - _GAUGE_WIDTH
    bar_w = wave_width / _WAVE_MAX_SAMPLES
    samples = collections.deque([0.0] * _WAVE_MAX_SAMPLES, maxlen=_WAVE_MAX_SAMPLES)
    bar_ids = [
        wave_canvas.create_rectangle(0, 0, 0, 0, outline="", fill=_WAVE_BAR_QUIET)
        for _ in range(_WAVE_MAX_SAMPLES)
    ]

    def poll_meter():
        if not top.winfo_exists():
            return
        try:
            level = max(0.0, get_level()) if get_level else 0.0
            threshold = max(1e-6, get_threshold()) if get_threshold else 1.0
            multiple = level / threshold
        except Exception:
            multiple = 0.0

        frac = min(1.0, multiple / _MAX_SHOWN_MULTIPLE)
        needle_y = bar_y1 - frac * bar_height
        gauge_canvas.coords(needle, bar_x0 - 3, needle_y - 2, bar_x1 + 3, needle_y + 2)

        samples.append(multiple)
        for i, m in enumerate(samples):
            wfrac = min(1.0, m / _WAVE_MAX_MULTIPLE)
            h = wfrac * (_METER_HEIGHT - 4)
            x0 = i * bar_w + 1
            x1 = x0 + max(1.0, bar_w - 1)
            y1 = _METER_HEIGHT - 2
            y0 = y1 - h
            wave_canvas.coords(bar_ids[i], x0, y0, x1, y1)
            wave_canvas.itemconfig(bar_ids[i], fill=_wave_bar_color(m))

        try:
            top.after(80, poll_meter)
        except tk.TclError:
            pass  # window was destroyed between the check and this call

    def poll_status():
        if not top.winfo_exists():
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
                parts.append(f"Kata hari ini: {day.get('words_typed', 0)} | Dipakai: {day.get('chunks', 0)}x")
            except Exception:
                pass
        if get_processing is not None:
            try:
                info = get_processing()
                proc_line = _format_processing(info).replace("\n", " | ")
                if proc_line:
                    parts.append(proc_line)
            except Exception:
                pass
        status_text.config(text="  |  ".join(parts))
        try:
            top.after(_STATUS_POLL_MS, poll_status)
        except tk.TclError:
            pass

    top.after(0, poll_meter)
    top.after(0, poll_status)

    top.lift()
    return top, text_box


def apply_tokens(text_widget: tk.Text, tokens: list[Token]) -> None:
    """Applies the same tokens typer.execute() would send to the OS, as
    plain Tk Text edits instead - always at the end of the buffer, same
    as how real typing lands wherever the OS cursor happens to be (not
    at the user's current edit position in this window, if they've
    clicked elsewhere in it to fix something)."""
    if text_widget is None:
        return
    try:
        for token in tokens:
            if isinstance(token, TypeText):
                text_widget.insert("end", token.text)
            elif isinstance(token, PressKey):
                _apply_key(text_widget, token.key)
        text_widget.see("end")
    except tk.TclError:
        pass  # window was closed between the check and this call


def _apply_key(text_widget: tk.Text, key_spec: str) -> None:
    key = key_spec.lower()
    if key == "enter":
        text_widget.insert("end", "\n")
    elif key == "tab":
        text_widget.insert("end", "\t")
    elif key == "space":
        text_widget.insert("end", " ")
    elif key == "backspace":
        text_widget.delete("end-2c", "end-1c")
    elif key == "ctrl+backspace":
        _delete_last_word(text_widget)
    else:
        # A literal punctuation key (".", ",", "?", "!", etc.)
        text_widget.insert("end", key_spec)


def _delete_last_word(text_widget: tk.Text) -> None:
    content = text_widget.get("1.0", "end-1c")
    match = re.search(r"\S+\s*$", content)
    if not match:
        return
    text_widget.delete(f"1.0+{match.start()}c", "end-1c")
