"""Small Tkinter window (opened from Settings -> Statistik & Lainnya) that
browses the dictation history (see history.py): every finished chunk's
final text, searchable, for a configurable number of days - copy one back
out, delete one you don't want kept, or clear everything."""
import tkinter as tk
from tkinter import ttk, messagebox

from . import history
from .config import update_config_value
from .i18n import t, set_language


def open_history_window(parent_root: tk.Tk, cfg: dict, on_retention_changed=None):
    set_language(cfg.get("ui_language", "id"))

    top = tk.Toplevel(parent_root)
    top.title(t("history_title"))
    top.geometry("620x480")
    top.attributes("-topmost", True)

    top_bar = ttk.Frame(top)
    top_bar.pack(fill="x", padx=10, pady=(10, 0))

    ttk.Label(top_bar, text=t("history_search")).pack(side="left")
    search_var = tk.StringVar(value="")
    search_entry = ttk.Entry(top_bar, textvariable=search_var, width=28)
    search_entry.pack(side="left", padx=(4, 10))

    ttk.Label(top_bar, text=t("history_retention")).pack(side="left")
    retention_var = tk.StringVar(value=str(cfg.get("history_retention_days", history.DEFAULT_RETENTION_DAYS)))
    ttk.Entry(top_bar, textvariable=retention_var, width=4).pack(side="left", padx=(4, 0))

    listbox = tk.Listbox(top, font=("Segoe UI", 9))
    listbox.pack(fill="both", expand=True, padx=10, pady=10)

    _entries = []  # kept in sync with listbox rows, index-aligned

    def _refresh(*_args):
        _entries.clear()
        listbox.delete(0, "end")
        for entry in history.load_entries(query=search_var.get().strip()):
            _entries.append(entry)
            snippet = entry.get("text", "").replace("\n", " ")
            if len(snippet) > 80:
                snippet = snippet[:80] + "..."
            listbox.insert("end", f"{entry.get('timestamp', '?')}  |  {snippet}")

    def _save_retention():
        try:
            days = float(retention_var.get().strip())
            if days <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("VoiceType", t("history_retention_invalid"), parent=top)
            return
        if days != cfg.get("history_retention_days", history.DEFAULT_RETENTION_DAYS):
            cfg["history_retention_days"] = days
            try:
                update_config_value("history_retention_days", days)
            except OSError:
                pass
            if on_retention_changed:
                on_retention_changed({"history_retention_days": days})

    def _on_copy():
        sel = listbox.curselection()
        if not sel:
            return
        text = _entries[sel[0]].get("text", "")
        top.clipboard_clear()
        top.clipboard_append(text)

    def _on_delete():
        sel = listbox.curselection()
        if not sel:
            return
        entry = _entries[sel[0]]
        history.delete_entry(entry.get("id", ""))
        _refresh()

    def _on_clear_all():
        if not messagebox.askyesno("VoiceType", t("history_clear_confirm"), parent=top):
            return
        history.clear_all()
        _refresh()

    search_entry.bind("<KeyRelease>", _refresh)

    btn_row = ttk.Frame(top)
    btn_row.pack(fill="x", padx=10, pady=(0, 10))
    ttk.Button(btn_row, text=t("history_copy"), command=_on_copy).pack(side="left")
    ttk.Button(btn_row, text=t("history_delete"), command=_on_delete).pack(side="left", padx=(6, 0))
    ttk.Button(btn_row, text=t("history_clear_all"), command=_on_clear_all).pack(side="left", padx=(6, 0))
    ttk.Button(btn_row, text=t("refresh"), command=lambda: (_save_retention(), _refresh())).pack(side="left", padx=(6, 0))
    ttk.Button(btn_row, text=t("close"), command=lambda: (_save_retention(), top.destroy())).pack(side="right")

    _refresh()
    top.lift()
    top.focus_force()
    return top
