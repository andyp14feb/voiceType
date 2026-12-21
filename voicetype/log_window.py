"""Small Tkinter window (opened from the tray) that shows the last N
lines of logs/app.log, so errors can be reviewed without needing the
terminal. N is configurable and remembered in config.yaml."""
import tkinter as tk
from tkinter import ttk

from .app_log import read_last_lines
from .config import update_config_value
from .i18n import t, set_language


def open_log_window(parent_root: tk.Tk, cfg: dict, on_line_count_changed=None):
    set_language(cfg.get("ui_language", "id"))

    top = tk.Toplevel(parent_root)
    top.title(t("log_title"))
    top.geometry("700x450")
    top.attributes("-topmost", True)

    top_bar = ttk.Frame(top)
    top_bar.pack(fill="x", padx=10, pady=(10, 0))

    ttk.Label(top_bar, text=t("log_show")).pack(side="left")
    count_var = tk.StringVar(value=str(cfg.get("log_view_lines", 100)))
    count_entry = ttk.Entry(top_bar, textvariable=count_var, width=6)
    count_entry.pack(side="left", padx=4)
    ttk.Label(top_bar, text=t("log_last_lines")).pack(side="left")

    text_box = tk.Text(top, wrap="none")
    text_box.pack(fill="both", expand=True, padx=10, pady=10)

    def _refresh():
        try:
            n = max(1, int(count_var.get()))
        except ValueError:
            n = cfg.get("log_view_lines", 100)
            count_var.set(str(n))

        if n != cfg.get("log_view_lines", 100):
            cfg["log_view_lines"] = n
            try:
                update_config_value("log_view_lines", n)
            except OSError:
                pass
            if on_line_count_changed:
                on_line_count_changed({"log_view_lines": n})

        text_box.delete("1.0", "end")
        text_box.insert("1.0", read_last_lines(n))
        text_box.see("end")

    ttk.Button(top_bar, text=t("refresh"), command=_refresh).pack(side="left", padx=(6, 0))
    ttk.Button(top_bar, text=t("close"), command=top.destroy).pack(side="right")

    _refresh()
    top.lift()
    top.focus_force()
    return top
