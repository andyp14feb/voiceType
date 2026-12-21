"""Floating "Live Caption" window: shows the dictated text as it's
typed, so you can see it (and catch mistakes) without looking at
wherever it's actually being typed - or, in "caption only" output mode,
as the only place the text goes at all. The text is a normal editable
Tk Text widget: you can fix it by hand and use the Copy button to grab
it for pasting elsewhere.

Stays open across recording sessions (unlike the gain window) so text
dictated across several start/stop toggles accumulates here until you
close the window yourself - it's meant as a running scratchpad, not a
per-session popup.

Runs as a Toplevel of the app's single persistent Tk root - see
main.py's notes on why all Tk calls must happen on that one thread."""
import collections
import re
import tkinter as tk
from tkinter import ttk

from .commands import Token, TypeText, PressKey
from .i18n import t

_WIDTH = 420
_HEIGHT = 280

# ---- Scrolling input-level waveform, shown above the caption text (same
# idea as gain_window's vertical gauge, drawn as a horizontal scrolling
# bar history instead - closer to the "live waveform while dictating"
# look). Colors/zones mirror gain_window's quiet/ideal/loud bands. ----
_WAVE_HEIGHT = 60
_WAVE_POLL_MS = 80
_WAVE_MAX_SAMPLES = 90
_WAVE_MAX_MULTIPLE = 10.0  # top of a bar = this many x vad_threshold
_WAVE_BG = "#1b1b1b"
_WAVE_BAR_QUIET = "#4a4a4a"
_WAVE_BAR_OK = "#3ba55d"
_WAVE_BAR_LOUD = "#e0c030"


def _wave_bar_color(multiple: float) -> str:
    if multiple >= 9.0:
        return _WAVE_BAR_LOUD
    if multiple >= 1.0:
        return _WAVE_BAR_OK
    return _WAVE_BAR_QUIET


def open_live_caption_window(parent_root: tk.Tk, on_close=None, get_level=None, get_threshold=None):
    """on_close() (optional) is called when the window is actually
    destroyed (its own close button), so the caller can drop its
    reference instead of holding on to a dead widget.

    get_level()/get_threshold() (optional, zero-arg callables - same
    contract as gain_window.open_gain_window) feed a scrolling mic-level
    waveform shown above the text. Omit either to leave the waveform
    area blank (e.g. no mic info available)."""
    top = tk.Toplevel(parent_root)
    top.title(t("caption_title"))
    top.geometry(f"{_WIDTH}x{_HEIGHT + _WAVE_HEIGHT}")
    top.attributes("-topmost", True)

    wave_canvas = tk.Canvas(top, width=_WIDTH, height=_WAVE_HEIGHT, bg=_WAVE_BG, highlightthickness=0)
    wave_canvas.pack(fill="x", side="top")

    text_box = tk.Text(top, wrap="word", undo=True, font=("Segoe UI", 11))
    text_box.pack(fill="both", expand=True, padx=8, pady=(8, 4))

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

    if get_level is not None and get_threshold is not None:
        samples = collections.deque([0.0] * _WAVE_MAX_SAMPLES, maxlen=_WAVE_MAX_SAMPLES)
        bar_w = _WIDTH / _WAVE_MAX_SAMPLES
        bar_ids = [
            wave_canvas.create_rectangle(0, 0, 0, 0, outline="", fill=_WAVE_BAR_QUIET)
            for _ in range(_WAVE_MAX_SAMPLES)
        ]

        def poll_wave():
            if not top.winfo_exists():
                return
            try:
                level = max(0.0, get_level())
                threshold = max(1e-6, get_threshold())
                multiple = level / threshold
            except Exception:
                multiple = 0.0
            samples.append(multiple)
            for i, m in enumerate(samples):
                frac = min(1.0, m / _WAVE_MAX_MULTIPLE)
                h = frac * (_WAVE_HEIGHT - 4)
                x0 = i * bar_w + 1
                x1 = x0 + max(1.0, bar_w - 1)
                y1 = _WAVE_HEIGHT - 2
                y0 = y1 - h
                wave_canvas.coords(bar_ids[i], x0, y0, x1, y1)
                wave_canvas.itemconfig(bar_ids[i], fill=_wave_bar_color(m))
            try:
                top.after(_WAVE_POLL_MS, poll_wave)
            except tk.TclError:
                pass  # window was destroyed between the check and this call

        top.after(0, poll_wave)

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
