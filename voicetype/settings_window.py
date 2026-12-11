"""A small Tkinter settings window, opened from the tray menu.

Runs as a Toplevel on the app's single persistent Tk root (see main.py) -
Tkinter is not thread-safe, so this must only ever be built/touched from
the thread running that root's mainloop.
"""
import shutil
import tkinter as tk
import webbrowser
from tkinter import ttk, messagebox, filedialog

from .config import update_config_value, update_voice_commands, DEFAULT_CONFIG_PATH
from .key_capture import capture_hotkey_combo, capture_single_key, capture_mouse_combo

GROQ_API_KEY_URL = "https://console.groq.com/keys"
OPENAI_API_KEY_URL = "https://platform.openai.com/api-keys"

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

    ttk.Label(frame, text="OpenAI API key:").grid(row=row, column=0, sticky="w", **pad)
    openai_cell = ttk.Frame(frame)
    openai_cell.grid(row=row, column=1, sticky="w", **pad)
    openai_key_var = tk.StringVar(value=cfg.get("openai_api_key", ""))
    ttk.Entry(openai_cell, textvariable=openai_key_var, width=22, show="*").pack(side="left")
    ttk.Button(
        openai_cell, text="Get my API key",
        command=lambda: webbrowser.open(OPENAI_API_KEY_URL),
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
    undo_hotkey_var = _assign_row("Hotkey undo chunk terakhir:", cfg.get("undo_hotkey", "<ctrl>+<alt>+z"), capture_hotkey_combo)
    hold_key_var = _assign_row("Tahan tombol (hold-to-talk):", cfg.get("push_to_talk_key"), capture_single_key)
    hold_mouse_var = _assign_row("Tahan klik mouse (hold-to-talk):", cfg.get("push_to_talk_mouse_button"), capture_mouse_combo)

    note = ttk.Label(
        frame,
        text="Klik \"Assign\" lalu langsung tekan tombol/klik yang diinginkan (tidak perlu diketik).\n"
             "Semua perubahan di atas langsung aktif tanpa restart app.",
        foreground="gray",
        justify="left",
    )
    note.grid(row=row, column=0, columnspan=2, sticky="w", **pad)
    row += 1

    # ---- Dictation cleanup toggles ----

    ttk.Separator(frame, orient="horizontal").grid(row=row, column=0, columnspan=2, sticky="ew", padx=10, pady=(4, 0))
    row += 1

    newline_var = tk.BooleanVar(value=cfg.get("newline_between_sessions", True))
    ttk.Checkbutton(
        frame, text="Enter otomatis tiap mulai bicara baru (push-to-talk/hotkey)",
        variable=newline_var,
    ).grid(row=row, column=0, columnspan=2, sticky="w", **pad)
    row += 1

    stutter_var = tk.BooleanVar(value=cfg.get("remove_stutter_words", True))
    ttk.Checkbutton(
        frame, text="Hapus kata yang terucap gagap/berulang (\"saya saya\" -> \"saya\")",
        variable=stutter_var,
    ).grid(row=row, column=0, columnspan=2, sticky="w", **pad)
    row += 1

    numbers_var = tk.BooleanVar(value=cfg.get("convert_number_words", True))
    ttk.Checkbutton(
        frame, text="Konversi angka yang diucapkan jadi digit (\"dua ribu\" -> \"2000\")",
        variable=numbers_var,
    ).grid(row=row, column=0, columnspan=2, sticky="w", **pad)
    row += 1

    # ---- Voice commands editor (kata kode suara -> aksi) ----

    commands = dict(cfg.get("voice_commands", {}))

    ttk.Separator(frame, orient="horizontal").grid(row=row, column=0, columnspan=2, sticky="ew", padx=10, pady=(4, 0))
    row += 1

    ttk.Label(frame, text="Kata kode suara:").grid(row=row, column=0, sticky="nw", **pad)

    cmd_cell = ttk.Frame(frame)
    cmd_cell.grid(row=row, column=1, sticky="w", **pad)

    cmd_listbox = tk.Listbox(cmd_cell, width=32, height=6)
    cmd_listbox.pack(side="left")

    def _refresh_cmd_listbox():
        cmd_listbox.delete(0, "end")
        for phrase, action in commands.items():
            cmd_listbox.insert("end", f"{phrase}  ->  {action}")

    _refresh_cmd_listbox()

    cmd_btns = ttk.Frame(cmd_cell)
    cmd_btns.pack(side="left", padx=(6, 0), fill="y")

    def _prompt_phrase_action(initial_phrase="", initial_action=""):
        """Small blocking dialog to type a phrase and its action. Returns
        (phrase, action) or None if cancelled."""
        dlg = tk.Toplevel(top)
        dlg.title("Kata kode suara")
        dlg.resizable(False, False)
        dlg.transient(top)
        dlg.attributes("-topmost", True)

        ttk.Label(dlg, text="Ucapkan (phrase):").grid(row=0, column=0, sticky="w", padx=8, pady=6)
        phrase_var = tk.StringVar(value=initial_phrase)
        ttk.Entry(dlg, textvariable=phrase_var, width=28).grid(row=0, column=1, padx=8, pady=6)

        ttk.Label(dlg, text="Aksi (contoh: enter, ., ,, ?, !, space,\nbackspace, tab, ctrl+backspace):").grid(
            row=1, column=0, sticky="w", padx=8, pady=6
        )
        action_var = tk.StringVar(value=initial_action)
        ttk.Entry(dlg, textvariable=action_var, width=28).grid(row=1, column=1, padx=8, pady=6)

        result = {}

        def on_ok():
            phrase = phrase_var.get().strip().lower()
            action = action_var.get().strip()
            if not phrase or not action:
                messagebox.showerror("VoiceType", "Phrase dan aksi tidak boleh kosong.", parent=dlg)
                return
            result["phrase"] = phrase
            result["action"] = action
            dlg.destroy()

        btn_row = ttk.Frame(dlg)
        btn_row.grid(row=2, column=0, columnspan=2, pady=8)
        ttk.Button(btn_row, text="OK", command=on_ok).pack(side="left", padx=5)
        ttk.Button(btn_row, text="Batal", command=dlg.destroy).pack(side="left", padx=5)

        dlg.lift()
        dlg.focus_force()
        dlg.wait_window()
        return (result["phrase"], result["action"]) if result else None

    def on_add_cmd():
        picked = _prompt_phrase_action()
        if picked:
            phrase, action = picked
            commands[phrase] = action
            _refresh_cmd_listbox()

    def on_edit_cmd():
        sel = cmd_listbox.curselection()
        if not sel:
            return
        old_phrase = list(commands.keys())[sel[0]]
        picked = _prompt_phrase_action(old_phrase, commands[old_phrase])
        if picked:
            new_phrase, action = picked
            if new_phrase != old_phrase:
                del commands[old_phrase]
            commands[new_phrase] = action
            _refresh_cmd_listbox()

    def on_remove_cmd():
        sel = cmd_listbox.curselection()
        if not sel:
            return
        phrase = list(commands.keys())[sel[0]]
        del commands[phrase]
        _refresh_cmd_listbox()

    ttk.Button(cmd_btns, text="Tambah", command=on_add_cmd).pack(fill="x", pady=2)
    ttk.Button(cmd_btns, text="Edit", command=on_edit_cmd).pack(fill="x", pady=2)
    ttk.Button(cmd_btns, text="Hapus", command=on_remove_cmd).pack(fill="x", pady=2)
    row += 1

    button_frame = ttk.Frame(frame)
    button_frame.grid(row=row, column=0, columnspan=2, pady=10)

    def on_save():
        changed = {}

        new_groq_key = groq_key_var.get().strip()
        if new_groq_key != (cfg.get("groq_api_key") or ""):
            changed["groq_api_key"] = new_groq_key

        new_openai_key = openai_key_var.get().strip()
        if new_openai_key != (cfg.get("openai_api_key") or ""):
            changed["openai_api_key"] = new_openai_key

        new_lang = _LANGUAGE_OPTIONS[lang_var.get()]
        if new_lang != cfg.get("language"):
            changed["language"] = new_lang

        new_hotkey = hotkey_var.get().strip()
        if new_hotkey and new_hotkey != "(belum di-set)" and new_hotkey != cfg.get("hotkey"):
            changed["hotkey"] = new_hotkey

        new_undo_hotkey = undo_hotkey_var.get().strip()
        new_undo_hotkey = None if new_undo_hotkey in ("", "(belum di-set)") else new_undo_hotkey
        if new_undo_hotkey != cfg.get("undo_hotkey"):
            changed["undo_hotkey"] = new_undo_hotkey

        new_hold_key = hold_key_var.get().strip()
        new_hold_key = None if new_hold_key in ("", "(belum di-set)") else new_hold_key
        if new_hold_key != cfg.get("push_to_talk_key"):
            changed["push_to_talk_key"] = new_hold_key

        new_hold_mouse = hold_mouse_var.get().strip()
        new_hold_mouse = None if new_hold_mouse in ("", "(belum di-set)") else new_hold_mouse
        if new_hold_mouse != cfg.get("push_to_talk_mouse_button"):
            changed["push_to_talk_mouse_button"] = new_hold_mouse

        new_newline = newline_var.get()
        if new_newline != cfg.get("newline_between_sessions", True):
            changed["newline_between_sessions"] = new_newline

        new_stutter = stutter_var.get()
        if new_stutter != cfg.get("remove_stutter_words", True):
            changed["remove_stutter_words"] = new_stutter

        new_numbers = numbers_var.get()
        if new_numbers != cfg.get("convert_number_words", True):
            changed["convert_number_words"] = new_numbers

        if commands != cfg.get("voice_commands", {}):
            changed["voice_commands"] = dict(commands)

        try:
            for key, value in changed.items():
                if key == "voice_commands":
                    update_voice_commands(value)
                else:
                    update_config_value(key, value)
        except Exception as e:
            messagebox.showerror("VoiceType", f"Gagal menyimpan: {e}", parent=top)
            return

        top.destroy()
        if changed:
            on_saved(changed)

    ttk.Button(button_frame, text="Simpan", command=on_save).pack(side="left", padx=5)
    ttk.Button(button_frame, text="Batal", command=top.destroy).pack(side="left", padx=5)

    def on_export():
        dest = filedialog.asksaveasfilename(
            parent=top, title="Export config",
            defaultextension=".yaml", initialfile="voicetype_config_backup.yaml",
            filetypes=[("YAML", "*.yaml"), ("Semua file", "*.*")],
        )
        if not dest:
            return
        try:
            shutil.copy(DEFAULT_CONFIG_PATH, dest)
            messagebox.showinfo(
                "VoiceType", f"Config diexport ke {dest}.\n\nFile ini berisi API key kamu - simpan dengan aman.",
                parent=top,
            )
        except OSError as e:
            messagebox.showerror("VoiceType", f"Gagal export: {e}", parent=top)

    def on_import():
        src = filedialog.askopenfilename(
            parent=top, title="Import config",
            filetypes=[("YAML", "*.yaml"), ("Semua file", "*.*")],
        )
        if not src:
            return
        if not messagebox.askyesno(
            "VoiceType",
            "Ini akan menimpa config.yaml saat ini. Lanjutkan?\n\n"
            "Aplikasi perlu di-restart setelah ini agar semua pengaturan terpakai.",
            parent=top,
        ):
            return
        try:
            shutil.copy(src, DEFAULT_CONFIG_PATH)
            messagebox.showinfo("VoiceType", "Config diimport. Silakan restart VoiceType.", parent=top)
            top.destroy()
        except OSError as e:
            messagebox.showerror("VoiceType", f"Gagal import: {e}", parent=top)

    io_frame = ttk.Frame(frame)
    io_frame.grid(row=row + 1, column=0, columnspan=2, pady=(0, 10))
    ttk.Button(io_frame, text="Export Settings...", command=on_export).pack(side="left", padx=5)
    ttk.Button(io_frame, text="Import Settings...", command=on_import).pack(side="left", padx=5)

    top.lift()
    top.focus_force()
    return top
