"""Generic read-only text result window with a Copy-to-clipboard button -
used wherever a result (e.g. the "Bandingkan chunk terakhir" transcript
comparison) used to be shown in a plain messagebox, which has no Copy
button and truncates/wraps badly for longer text.

Runs as a Toplevel of the app's single persistent Tk root - see
main.py's notes on why all Tk calls must happen on that one thread."""
import tkinter as tk
from tkinter import ttk

from .i18n import t

_WIDTH = 520
_HEIGHT = 360


def show_text_result(parent_root: tk.Tk, title: str, text: str):
    top = tk.Toplevel(parent_root)
    top.title(title)
    top.geometry(f"{_WIDTH}x{_HEIGHT}")

    text_box = tk.Text(top, wrap="word", font=("Segoe UI", 10))
    text_box.pack(fill="both", expand=True, padx=8, pady=(8, 4))
    text_box.insert("1.0", text)
    text_box.configure(state="normal")  # selectable/editable-looking, but we only use it for display + copy

    btn_row = ttk.Frame(top)
    btn_row.pack(fill="x", padx=8, pady=(0, 8))

    def on_copy():
        top.clipboard_clear()
        top.clipboard_append(text_box.get("1.0", "end-1c"))

    ttk.Button(btn_row, text=t("caption_copy"), command=on_copy).pack(side="left")
    ttk.Button(btn_row, text=t("close"), command=top.destroy).pack(side="right")

    top.lift()
    return top
