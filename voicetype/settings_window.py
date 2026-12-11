"""A small Tkinter settings window, opened from the tray menu.

Runs as a Toplevel on the app's single persistent Tk root (see main.py) -
Tkinter is not thread-safe, so this must only ever be built/touched from
the thread running that root's mainloop.
"""
import tkinter as tk
import webbrowser
from tkinter import ttk, messagebox

from .config import update_config_value
from .key_capture import capture_hotkey_combo, capture_single_key, capture_mouse_combo

GROQ_API_KEY_URL = "https://console.groq.com/keys"

_LANGUAGE_OPTIONS = {
    "Indonesia (id)": "id",
    "English (en)": "en",
    "Auto-detect (campur, lebih lambat)": None,
}
_LANGUAGE_LABELS = {v: k for k, v in _LANGUAGE_OPTIONS.items()}


def open_settings_window(parent_root: tk.Tk, cfg: dict, on_saved):
    """Opens the settings window as a Toplevel of `parent_root`. `on_saved`
    is called (on the Tk thread) after the user clicks Save, with the dict
    of changed {key: value} pairs. Returns immediately (non-blocking) -
    the window closes itself on Save/Cancel/X."""
    top = tk.Toplevel(parent_root)
    top.title("VoiceType - Settings")
    top.resizable(False, False)
    top.attributes("-topmost", True)

    pad = {"padx": 10, "pady": 6}

    frame = ttk.Frame(top)
    frame.pack(fill="both", expand=True)

    row = 0

    ttk.Label(frame, text="Groq API key:").grid(row=row, column=0, sticky="w", **pad)
    groq_cell = ttk.Frame(frame)
    groq_cell.grid(row=row, column=1, sticky="w", **pad)
    groq_key_var = tk.StringVar(value=cfg.get("groq_api_key", ""))
    ttk.Entry(groq_cell, textvariable=groq_key_var, width=22, show="*").pack(side="left")
    ttk.Button(
        groq_cell, text="Get my API key",
        command=lambda: webbrowser.open(GROQ_API_KEY_URL),
    ).pack(side="left", padx=(6, 0))
    row += 1

    ttk.Label(frame, text="Bahasa:").grid(row=row, column=0, sticky="w", **pad)
    current_lang_label = _LANGUAGE_LABELS.get(cfg.get("language"), "Indonesia (id)")
    lang_var = tk.StringVar(value=current_lang_label)
    ttk.Combobox(
        frame, textvariable=lang_var, values=list(_LANGUAGE_OPTIONS.keys()),
        state="readonly", width=29,
    ).grid(row=row, column=1, **pad)
    row += 1

    # ---- Assign-by-action fields (hotkey / hold-key / hold-mouse) ----

    def _assign_row(label_text, initial_value, capture_fn):
        nonlocal row
        ttk.Label(frame, text=label_text).grid(row=row, column=0, sticky="w", **pad)
        var = tk.StringVar(value=initial_value or "(belum di-set)")

        cell = ttk.Frame(frame)
        cell.grid(row=row, column=1, sticky="w", **pad)
        entry = ttk.Entry(cell, textvariable=var, width=22, state="readonly")
        entry.pack(side="left")

        def on_assign():
            captured = capture_fn(top)
            if captured:
                var.set(captured)

        ttk.Button(cell, text="Assign", command=on_assign).pack(side="left", padx=(6, 0))
        row += 1
        return var

    hotkey_var = _assign_row("Hotkey toggle:", cfg.get("hotkey", "<ctrl>+<alt>+v"), capture_hotkey_combo)
    hold_key_var = _assign_row("Tahan tombol (hold-to-talk):", cfg.get("push_to_talk_key"), capture_single_key)
    hold_mouse_var = _assign_row("Tahan klik mouse (hold-to-talk):", cfg.get("push_to_talk_mouse_button"), capture_mouse_combo)

    note = ttk.Label(
        frame,
        text="Klik \"Assign\" lalu langsung tekan tombol/klik yang diinginkan (tidak perlu diketik).\n"
             "Hotkey toggle baru berlaku setelah restart app. Hold key/mouse langsung berlaku.",
        foreground="gray",
        justify="left",
    )
    note.grid(row=row, column=0, columnspan=2, sticky="w", **pad)
    row += 1

    button_frame = ttk.Frame(frame)
    button_frame.grid(row=row, column=0, columnspan=2, pady=10)

    def on_save():
        changed = {}

        new_groq_key = groq_key_var.get().strip()
        if new_groq_key != (cfg.get("groq_api_key") or ""):
            changed["groq_api_key"] = new_groq_key

        new_lang = _LANGUAGE_OPTIONS[lang_var.get()]
        if new_lang != cfg.get("language"):
            changed["language"] = new_lang

        new_hotkey = hotkey_var.get().strip()
        if new_hotkey and new_hotkey != "(belum di-set)" and new_hotkey != cfg.get("hotkey"):
            changed["hotkey"] = new_hotkey

        new_hold_key = hold_key_var.get().strip()
        new_hold_key = None if new_hold_key in ("", "(belum di-set)") else new_hold_key
        if new_hold_key != cfg.get("push_to_talk_key"):
            changed["push_to_talk_key"] = new_hold_key

        new_hold_mouse = hold_mouse_var.get().strip()
        new_hold_mouse = None if new_hold_mouse in ("", "(belum di-set)") else new_hold_mouse
        if new_hold_mouse != cfg.get("push_to_talk_mouse_button"):
            changed["push_to_talk_mouse_button"] = new_hold_mouse

        try:
            for key, value in changed.items():
                update_config_value(key, value)
        except Exception as e:
            messagebox.showerror("VoiceType", f"Gagal menyimpan: {e}", parent=top)
            return

        top.destroy()
        if changed:
            on_saved(changed)

    ttk.Button(button_frame, text="Simpan", command=on_save).pack(side="left", padx=5)
    ttk.Button(button_frame, text="Batal", command=top.destroy).pack(side="left", padx=5)

    top.lift()
    top.focus_force()
    return top
