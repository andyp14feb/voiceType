"""Floating "Live Caption" window: shows the dictated text as it's
typed, so you can see it (and catch mistakes) without looking at
wherever it's actually being typed - or, in "caption only"/"clipboard"
output mode, as the only (or main) place the text goes at all. The text
is a normal editable Tk Text widget: you can fix it by hand and use the
Copy button to grab it for pasting elsewhere.

This is the single window for "what's happening while I dictate": a
mic-level gauge, engine/stats info, a row of status lamps (listening /
processing chunk / sending to LLM / chunk progress), and the caption
text itself - all in one place instead of split across separate popups.

Stays open across recording sessions (unlike the old separate gain
window) so text dictated across several start/stop toggles accumulates
here until you close the window yourself - it's meant as a running
scratchpad, not a per-session popup.

Runs as a Toplevel of the app's single persistent Tk root - see
main.py's notes on why all Tk calls must happen on that one thread."""
import re
import tkinter as tk
from tkinter import ttk

from .commands import Token, TypeText, PressKey
from .i18n import t
from .gain_window import _format_processing, _MAX_SHOWN_MULTIPLE

_WIDTH = 440
_HEIGHT = 280

# ---- Top row: a narrow vertical gauge (quiet/ideal/loud zones, same
# as the old gain window) next to engine/stats info text. ----
_METER_HEIGHT = 56
_GAUGE_WIDTH = 40
_METER_BG = "#1b1b1b"

# ---- Status-lamp row: 4 small colored dots + labels. ----
_LAMP_ON = "#3ba55d"
_LAMP_OFF = "#555555"
_LAMP_SIZE = 10

_STATUS_POLL_MS = 1000
_INDICATOR_POLL_MS = 250


def open_live_caption_window(
    parent_root: tk.Tk, on_close=None, get_level=None, get_threshold=None,
    get_stats=None, get_engine_name=None, get_processing=None,
    get_live_status=None, on_open_settings=None, on_switch_engine=None,
    list_engines=None, get_engine_id=None,
):
    """on_close() (optional) is called when the window is actually
    destroyed (its own close button), so the caller can drop its
    reference instead of holding on to a dead widget.

    get_level()/get_threshold() (optional, zero-arg callables - same
    contract as gain_window.open_gain_window) feed the mic-level
    gauge. get_stats()/get_engine_name()/get_processing() (all
    optional) feed the engine/stats info text next to the gauge.
    get_live_status() (optional, zero-arg callable returning a dict
    with "listening"/"processing_chunk"/"llm_waiting" bools and a
    "chunk_progress" string) feeds the status-lamp row. Omit any of
    these to leave that part blank/off.

    on_open_settings() (optional, zero-arg) opens the Settings window
    from a button here, so switching engine or tweaking anything else
    doesn't require hunting for the tray icon. list_engines()
    (optional, zero-arg, returns a list of (name, label) tuples),
    get_engine_id() (optional, zero-arg, returns the current raw
    engine name - distinct from get_engine_name()'s human label, used
    only in the info text) and on_switch_engine(name) feed an
    engine-picker Combobox next to it - same switch_engine() the tray
    menu already uses, so picking one here behaves identically."""
    top = tk.Toplevel(parent_root)
    top.title(t("caption_title"))
    top.geometry(f"{_WIDTH}x{_HEIGHT + _METER_HEIGHT + 30}")
    top.minsize(360, 260)
    top.attributes("-topmost", True)

    # ---- Row 1: gauge + engine/stats info ----
    meter_frame = tk.Frame(top, bg=_METER_BG)
    meter_frame.pack(fill="x", side="top")

    gauge_canvas = tk.Canvas(meter_frame, width=_GAUGE_WIDTH, height=_METER_HEIGHT, bg=_METER_BG, highlightthickness=0)
    gauge_canvas.pack(side="left")

    info_text = tk.Label(
        meter_frame, text="", justify="left", anchor="w", bg=_METER_BG, fg="#dddddd",
        font=("Segoe UI", 9), padx=8,
    )
    info_text.pack(side="left", fill="both", expand=True)

    # ---- Row 2: status lamps ----
    lamp_frame = tk.Frame(top, bg="#f0f0f0")
    lamp_frame.pack(fill="x", side="top")

    def _make_lamp(label_text):
        cell = tk.Frame(lamp_frame, bg="#f0f0f0")
        cell.pack(side="left", padx=(8, 0), pady=4)
        dot = tk.Canvas(cell, width=_LAMP_SIZE, height=_LAMP_SIZE, bg="#f0f0f0", highlightthickness=0)
        dot.pack(side="left")
        dot_id = dot.create_oval(1, 1, _LAMP_SIZE - 1, _LAMP_SIZE - 1, fill=_LAMP_OFF, outline="")
        tk.Label(cell, text=label_text, bg="#f0f0f0", fg="#333333", font=("Segoe UI", 8)).pack(side="left", padx=(4, 0))
        return dot, dot_id

    lamp_listening, lamp_listening_id = _make_lamp(t("caption_lamp_listening"))
    lamp_chunk, lamp_chunk_id = _make_lamp(t("caption_lamp_processing"))
    lamp_llm, lamp_llm_id = _make_lamp(t("caption_lamp_llm"))

    progress_label = tk.Label(
        lamp_frame, text="", bg="#f0f0f0", fg="#666666", font=("Segoe UI", 8),
    )
    progress_label.pack(side="left", padx=(10, 8))

    # ---- Bottom button row, packed BEFORE the text box so it always
    # keeps its own space (packing fill+expand widgets first would
    # otherwise claim all remaining room and squeeze this to 0px). ----
    btn_row = ttk.Frame(top)
    btn_row.pack(fill="x", side="bottom", padx=8, pady=8)

    text_box = tk.Text(top, wrap="word", undo=True, font=("Segoe UI", 11))
    text_box.pack(fill="both", expand=True, padx=8, pady=(4, 0))

    def on_copy():
        content = text_box.get("1.0", "end-1c")
        top.clipboard_clear()
        top.clipboard_append(content)

    def on_clear():
        text_box.delete("1.0", "end")

    ttk.Button(btn_row, text=t("caption_copy"), command=on_copy).pack(side="left")
    ttk.Button(btn_row, text=t("caption_clear"), command=on_clear).pack(side="left", padx=(6, 0))
    if on_open_settings is not None:
        ttk.Button(
            btn_row, text=t("caption_settings"), command=on_open_settings,
        ).pack(side="left", padx=(6, 0))
    ttk.Button(btn_row, text=t("close"), command=top.destroy).pack(side="right")

    engine_var = tk.StringVar()
    engine_combo = None
    if list_engines is not None and on_switch_engine is not None:
        engine_combo = ttk.Combobox(btn_row, textvariable=engine_var, state="readonly", width=20)
        engine_combo.pack(side="right", padx=(0, 6))

        def _refresh_engine_choices():
            try:
                choices = list_engines() or []
            except Exception:
                choices = []
            engine_combo._names = [name for name, _label in choices]
            engine_combo["values"] = [label for _name, label in choices]
            current = get_engine_id() if get_engine_id else None
            for name, label in choices:
                if name == current:
                    engine_var.set(label)
                    break

        def _on_engine_picked(_event=None):
            try:
                idx = engine_combo.current()
                if idx >= 0:
                    on_switch_engine(engine_combo._names[idx])
            except Exception:
                pass

        engine_combo.bind("<<ComboboxSelected>>", _on_engine_picked)
        _refresh_engine_choices()

    def _on_destroy(event):
        if event.widget is top and on_close:
            on_close()

    top.bind("<Destroy>", _on_destroy)

    # ---- Vertical gauge (bottom = too quiet, top = too loud) ----
    bar_x0, bar_x1 = 12, 28
    bar_y0, bar_y1 = 6, _METER_HEIGHT - 6
    bar_height = bar_y1 - bar_y0
    gauge_canvas.create_rectangle(bar_x0 - 2, bar_y0 - 2, bar_x1 + 2, bar_y1 + 2, outline="#555555")
    needle = gauge_canvas.create_rectangle(bar_x0 - 3, bar_y1, bar_x1 + 3, bar_y1, outline="#ffffff", fill="#ffffff")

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
        info_text.config(text="\n".join(parts))
        if engine_combo is not None and get_engine_id is not None:
            try:
                current = get_engine_id()
                names = getattr(engine_combo, "_names", [])
                idx = names.index(current) if current in names else -1
                if idx >= 0 and engine_combo.current() != idx:
                    engine_combo.current(idx)
            except Exception:
                pass
        try:
            top.after(_STATUS_POLL_MS, poll_status)
        except tk.TclError:
            pass

    def poll_indicators():
        if not top.winfo_exists():
            return
        status = {}
        if get_live_status is not None:
            try:
                status = get_live_status() or {}
            except Exception:
                status = {}
        lamp_listening.itemconfig(
            lamp_listening_id, fill=_LAMP_ON if status.get("listening") else _LAMP_OFF
        )
        lamp_chunk.itemconfig(
            lamp_chunk_id, fill=_LAMP_ON if status.get("processing_chunk") else _LAMP_OFF
        )
        lamp_llm.itemconfig(
            lamp_llm_id, fill=_LAMP_ON if status.get("llm_waiting") else _LAMP_OFF
        )
        progress_label.config(text=status.get("chunk_progress") or "")
        try:
            top.after(_INDICATOR_POLL_MS, poll_indicators)
        except tk.TclError:
            pass

    top.after(0, poll_meter)
    top.after(0, poll_status)
    top.after(0, poll_indicators)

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
