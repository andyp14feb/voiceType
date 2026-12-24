"""A small Tkinter settings window, opened from the tray menu.

Runs as a Toplevel on the app's single persistent Tk root (see main.py) -
Tkinter is not thread-safe, so this must only ever be built/touched from
the thread running that root's mainloop.

Laid out as a ttk.Notebook with one tab per topic (API/engine, hotkeys,
dictation behavior, LLM, voice commands, log & backup) instead of one
long scrolling page - each tab is short enough to fit without scrolling,
and Save/Cancel stay visible below the tabs regardless of which one is
open.
"""
import os
import shutil
import sys
import tkinter as tk
import webbrowser
from tkinter import ttk, messagebox, filedialog

from .config import update_config_value, update_voice_commands, update_list_value, DEFAULT_CONFIG_PATH
from . import model_catalog
from .key_capture import capture_hotkey_combo, capture_single_key, capture_mouse_combo
from .version import VERSION
from .i18n import t, set_language, get_language

GROQ_API_KEY_URL = "https://console.groq.com/keys"
OPENAI_API_KEY_URL = "https://platform.openai.com/api-keys"

if getattr(sys, "frozen", False):
    _BASE_DIR = os.path.dirname(sys.executable)
else:
    _BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_LOGO_PATH = os.path.join(_BASE_DIR, "voicetype", "icon.ico")


def open_settings_window(
    parent_root: tk.Tk, cfg: dict, on_saved,
    on_show_stats=None, on_show_about=None, on_compare_last_chunk=None, on_show_log=None,
    on_switch_engine=None, on_show_history=None,
):
    """Opens the settings window as a Toplevel of `parent_root`. `on_saved`
    is called (on the Tk thread) after the user clicks Save, with the dict
    of changed {key: value} pairs. Returns immediately (non-blocking) -
    the window closes itself on Save/Cancel/X.

    on_show_stats/on_show_about/on_compare_last_chunk/on_show_log
    (all optional, zero-arg callables) back the buttons on the "Stats &
    More" tab - the tray menu itself only keeps Engine/Settings/Quit, so
    these other actions live here instead."""
    set_language(cfg.get("ui_language", "id"))

    _LLM_MODE_OPTIONS = {
        t("llm_original"): "original",
        t("llm_autocorrect"): "autocorrect",
        t("llm_paraphrase"): "paraphrase",
    }
    _LLM_MODE_LABELS = {v: k for k, v in _LLM_MODE_OPTIONS.items()}
    _LANGUAGE_OPTIONS = {
        t("lang_id"): "id",
        t("lang_en"): "en",
        t("lang_auto"): None,
    }
    _LANGUAGE_LABELS = {v: k for k, v in _LANGUAGE_OPTIONS.items()}
    _OUTPUT_MODE_OPTIONS = {
        t("output_direct_typing"): "direct_typing",
        t("output_caption_only"): "caption_only",
        t("output_clipboard"): "clipboard",
    }
    _OUTPUT_MODE_LABELS = {v: k for k, v in _OUTPUT_MODE_OPTIONS.items()}

    top = tk.Toplevel(parent_root)
    top.title(f"{t('settings_title')} (v{VERSION})")
    top.resizable(False, False)
    top.attributes("-topmost", True)

    pad = {"padx": 10, "pady": 6}

    # ---- Top bar: logo + ID/EN language switch, top-right ----

    top_bar = ttk.Frame(top)
    top_bar.pack(fill="x", padx=10, pady=(8, 0))
    top_bar.columnconfigure(0, weight=1)

    try:
        from PIL import Image, ImageTk
        _logo_img = ImageTk.PhotoImage(Image.open(_LOGO_PATH).resize((24, 24)))
        logo_label = ttk.Label(top_bar, image=_logo_img)
        logo_label.image = _logo_img  # keep a reference alive
        logo_label.grid(row=0, column=1, sticky="e", padx=(0, 6))
    except Exception:
        pass

    def on_switch_language():
        new_lang = "en" if get_language() == "id" else "id"
        try:
            update_config_value("ui_language", new_lang)
        except OSError:
            pass
        cfg["ui_language"] = new_lang
        top.destroy()
        open_settings_window(parent_root, cfg, on_saved)

    switch_label = "EN" if get_language() == "id" else "ID"
    ttk.Button(top_bar, text=switch_label, width=4, command=on_switch_language).grid(row=0, column=2, sticky="e")

    # ---- Tabbed body ----

    notebook = ttk.Notebook(top)
    notebook.pack(fill="both", expand=True, padx=10, pady=(6, 0))

    tab_api = ttk.Frame(notebook)
    tab_hotkey = ttk.Frame(notebook)
    tab_dictation = ttk.Frame(notebook)
    tab_llm = ttk.Frame(notebook)
    tab_commands = ttk.Frame(notebook)
    tab_models = ttk.Frame(notebook)
    tab_backup = ttk.Frame(notebook)
    tab_more = ttk.Frame(notebook)

    notebook.add(tab_api, text=t("tab_api"))
    notebook.add(tab_hotkey, text=t("tab_hotkey"))
    notebook.add(tab_dictation, text=t("tab_dictation"))
    notebook.add(tab_llm, text=t("tab_llm"))
    notebook.add(tab_commands, text=t("tab_commands"))
    notebook.add(tab_models, text=t("tab_models"))
    notebook.add(tab_backup, text=t("tab_backup"))
    notebook.add(tab_more, text=t("tab_more"))

    # ==== Tab: Engine & API ====

    row = 0
    frame = tab_api

    ttk.Label(frame, text=t("groq_api_key")).grid(row=row, column=0, sticky="w", **pad)
    groq_cell = ttk.Frame(frame)
    groq_cell.grid(row=row, column=1, sticky="w", **pad)
    groq_key_var = tk.StringVar(value=cfg.get("groq_api_key", ""))
    ttk.Entry(groq_cell, textvariable=groq_key_var, width=22, show="*").pack(side="left")
    ttk.Button(
        groq_cell, text=t("get_my_api_key"),
        command=lambda: webbrowser.open(GROQ_API_KEY_URL),
    ).pack(side="left", padx=(6, 0))
    row += 1

    ttk.Label(frame, text=t("openai_api_key")).grid(row=row, column=0, sticky="w", **pad)
    openai_cell = ttk.Frame(frame)
    openai_cell.grid(row=row, column=1, sticky="w", **pad)
    openai_key_var = tk.StringVar(value=cfg.get("openai_api_key", ""))
    ttk.Entry(openai_cell, textvariable=openai_key_var, width=22, show="*").pack(side="left")
    ttk.Button(
        openai_cell, text=t("get_my_api_key"),
        command=lambda: webbrowser.open(OPENAI_API_KEY_URL),
    ).pack(side="left", padx=(6, 0))
    row += 1

    ttk.Label(frame, text=t("openai_model")).grid(row=row, column=0, sticky="w", **pad)
    openai_model_var = tk.StringVar(value=cfg.get("openai_model", "whisper-1"))
    ttk.Entry(frame, textvariable=openai_model_var, width=32).grid(row=row, column=1, sticky="w", **pad)
    row += 1

    ttk.Label(frame, text=t("openai_compat_url")).grid(row=row, column=0, sticky="w", **pad)
    compat_url_var = tk.StringVar(value=cfg.get("openai_compat_url", ""))
    ttk.Entry(frame, textvariable=compat_url_var, width=32).grid(row=row, column=1, sticky="w", **pad)
    row += 1

    ttk.Label(frame, text=t("openai_compat_key")).grid(row=row, column=0, sticky="w", **pad)
    compat_key_var = tk.StringVar(value=cfg.get("openai_compat_api_key", ""))
    ttk.Entry(frame, textvariable=compat_key_var, width=32, show="*").grid(row=row, column=1, sticky="w", **pad)
    row += 1

    ttk.Label(frame, text=t("openai_compat_model")).grid(row=row, column=0, sticky="w", **pad)
    compat_model_var = tk.StringVar(value=cfg.get("openai_compat_model", ""))
    ttk.Entry(frame, textvariable=compat_model_var, width=32).grid(row=row, column=1, sticky="w", **pad)
    row += 1

    ttk.Label(frame, text=t("language_stt")).grid(row=row, column=0, sticky="w", **pad)
    current_lang_label = _LANGUAGE_LABELS.get(cfg.get("language"), t("lang_id"))
    lang_var = tk.StringVar(value=current_lang_label)
    ttk.Combobox(
        frame, textvariable=lang_var, values=list(_LANGUAGE_OPTIONS.keys()),
        state="readonly", width=29,
    ).grid(row=row, column=1, **pad)
    row += 1

    # ==== Tab: Hotkey ====

    row = 0
    frame = tab_hotkey

    def _assign_row(container, label_text, initial_value, capture_fn, grid_row):
        ttk.Label(container, text=label_text).grid(row=grid_row, column=0, sticky="w", **pad)
        var = tk.StringVar(value=initial_value or t("not_set"))

        cell = ttk.Frame(container)
        cell.grid(row=grid_row, column=1, sticky="w", **pad)
        entry = ttk.Entry(cell, textvariable=var, width=22, state="readonly")
        entry.pack(side="left")

        def on_assign():
            captured = capture_fn(top)
            if captured:
                var.set(captured)

        ttk.Button(cell, text=t("assign"), command=on_assign).pack(side="left", padx=(6, 0))
        return var

    toggle_group = ttk.LabelFrame(frame, text=t("toggle_group"))
    toggle_group.grid(row=row, column=0, columnspan=2, sticky="ew", padx=10, pady=(4, 0))
    hotkey_var = _assign_row(toggle_group, t("keyboard"), cfg.get("hotkey", "<ctrl>+<alt>+v"), capture_hotkey_combo, 0)
    undo_hotkey_var = _assign_row(toggle_group, t("keyboard_undo"), cfg.get("undo_hotkey", "<ctrl>+<alt>+z"), capture_hotkey_combo, 1)
    row += 1

    hold_group = ttk.LabelFrame(frame, text=t("hold_group"))
    hold_group.grid(row=row, column=0, columnspan=2, sticky="ew", padx=10, pady=(6, 0))
    hold_key_var = _assign_row(hold_group, t("keyboard"), cfg.get("push_to_talk_key"), capture_single_key, 0)
    hold_mouse_var = _assign_row(hold_group, t("mouse"), cfg.get("push_to_talk_mouse_button"), capture_mouse_combo, 1)
    row += 1

    ttk.Label(
        frame, text=t("assign_note"), foreground="gray", justify="left",
    ).grid(row=row, column=0, columnspan=2, sticky="w", **pad)
    row += 1

    # ==== Tab: Dictation (cleanup toggles, chunk timeout, output mode) ====

    row = 0
    frame = tab_dictation

    ttk.Label(frame, text=t("chunk_silence_timeout")).grid(row=row, column=0, sticky="w", **pad)
    chunk_silence_var = tk.StringVar(value=str(cfg.get("chunk_silence_timeout", 0.45)))
    ttk.Entry(frame, textvariable=chunk_silence_var, width=10).grid(row=row, column=1, sticky="w", **pad)
    row += 1

    ttk.Label(
        frame, text=t("chunk_silence_timeout_note"), foreground="gray", justify="left",
    ).grid(row=row, column=0, columnspan=2, sticky="w", **pad)
    row += 1

    ttk.Separator(frame, orient="horizontal").grid(row=row, column=0, columnspan=2, sticky="ew", padx=10, pady=(4, 0))
    row += 1

    newline_var = tk.BooleanVar(value=cfg.get("newline_between_sessions", True))
    ttk.Checkbutton(frame, text=t("cleanup_newline"), variable=newline_var).grid(row=row, column=0, columnspan=2, sticky="w", **pad)
    row += 1

    stutter_var = tk.BooleanVar(value=cfg.get("remove_stutter_words", True))
    ttk.Checkbutton(frame, text=t("cleanup_stutter"), variable=stutter_var).grid(row=row, column=0, columnspan=2, sticky="w", **pad)
    row += 1

    numbers_var = tk.BooleanVar(value=cfg.get("convert_number_words", True))
    ttk.Checkbutton(frame, text=t("cleanup_numbers"), variable=numbers_var).grid(row=row, column=0, columnspan=2, sticky="w", **pad)
    row += 1

    ttk.Separator(frame, orient="horizontal").grid(row=row, column=0, columnspan=2, sticky="ew", padx=10, pady=(4, 0))
    row += 1

    ttk.Label(frame, text=t("dictation_output")).grid(row=row, column=0, sticky="w", **pad)
    current_output_label = _OUTPUT_MODE_LABELS.get(cfg.get("dictation_output_mode", "direct_typing"), t("output_direct_typing"))
    output_mode_var = tk.StringVar(value=current_output_label)
    ttk.Combobox(
        frame, textvariable=output_mode_var, values=list(_OUTPUT_MODE_OPTIONS.keys()),
        state="readonly", width=42,
    ).grid(row=row, column=1, sticky="w", **pad)
    row += 1

    ttk.Separator(frame, orient="horizontal").grid(row=row, column=0, columnspan=2, sticky="ew", padx=10, pady=(4, 0))
    row += 1

    ttk.Label(frame, text=t("vocabulary_label")).grid(row=row, column=0, sticky="nw", **pad)
    vocabulary_text = tk.Text(frame, width=40, height=4, wrap="word")
    vocabulary_text.insert("1.0", "\n".join(cfg.get("vocabulary", [])))
    vocabulary_text.grid(row=row, column=1, sticky="w", **pad)
    row += 1

    ttk.Label(
        frame, text=t("vocabulary_note"), foreground="gray", justify="left",
    ).grid(row=row, column=0, columnspan=2, sticky="w", **pad)
    row += 1

    # ==== Tab: LLM ====

    row = 0
    frame = tab_llm

    ttk.Label(frame, text=t("llm_result")).grid(row=row, column=0, sticky="w", **pad)
    current_llm_label = _LLM_MODE_LABELS.get(cfg.get("llm_mode", "original"), t("llm_original"))
    llm_mode_var = tk.StringVar(value=current_llm_label)
    ttk.Combobox(
        frame, textvariable=llm_mode_var, values=list(_LLM_MODE_OPTIONS.keys()),
        state="readonly", width=29,
    ).grid(row=row, column=1, sticky="w", **pad)
    row += 1

    ttk.Label(frame, text=t("llm_prompt")).grid(row=row, column=0, sticky="nw", **pad)
    prompt_text = tk.Text(frame, width=40, height=5, wrap="word")
    prompt_text.insert("1.0", cfg.get("llm_paraphrase_prompt", ""))
    prompt_text.grid(row=row, column=1, sticky="w", **pad)
    row += 1

    ttk.Label(
        frame, text=t("llm_note"), foreground="gray", justify="left",
    ).grid(row=row, column=0, columnspan=2, sticky="w", **pad)
    row += 1

    # ==== Tab: Voice commands ====

    row = 0
    frame = tab_commands
    commands = dict(cfg.get("voice_commands", {}))

    ttk.Label(frame, text=t("voice_commands")).grid(row=row, column=0, sticky="nw", **pad)

    cmd_cell = ttk.Frame(frame)
    cmd_cell.grid(row=row, column=1, sticky="w", **pad)

    cmd_listbox = tk.Listbox(cmd_cell, width=32, height=8)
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
        dlg.title(t("cmd_dialog_title"))
        dlg.resizable(False, False)
        dlg.transient(top)
        dlg.attributes("-topmost", True)

        ttk.Label(dlg, text=t("cmd_phrase_label")).grid(row=0, column=0, sticky="w", padx=8, pady=6)
        phrase_var = tk.StringVar(value=initial_phrase)
        ttk.Entry(dlg, textvariable=phrase_var, width=28).grid(row=0, column=1, padx=8, pady=6)

        ttk.Label(dlg, text=t("cmd_action_label")).grid(
            row=1, column=0, sticky="w", padx=8, pady=6
        )
        action_var = tk.StringVar(value=initial_action)
        ttk.Entry(dlg, textvariable=action_var, width=28).grid(row=1, column=1, padx=8, pady=6)

        result = {}

        def on_ok():
            phrase = phrase_var.get().strip().lower()
            action = action_var.get().strip()
            if not phrase or not action:
                messagebox.showerror("VoiceType", t("cmd_empty_error"), parent=dlg)
                return
            result["phrase"] = phrase
            result["action"] = action
            dlg.destroy()

        btn_row = ttk.Frame(dlg)
        btn_row.grid(row=2, column=0, columnspan=2, pady=8)
        ttk.Button(btn_row, text=t("ok"), command=on_ok).pack(side="left", padx=5)
        ttk.Button(btn_row, text=t("cancel"), command=dlg.destroy).pack(side="left", padx=5)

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

    ttk.Button(cmd_btns, text=t("add"), command=on_add_cmd).pack(fill="x", pady=2)
    ttk.Button(cmd_btns, text=t("edit"), command=on_edit_cmd).pack(fill="x", pady=2)
    ttk.Button(cmd_btns, text=t("remove"), command=on_remove_cmd).pack(fill="x", pady=2)
    row += 1

    ttk.Label(
        frame, text=t("cmd_note"), foreground="gray", justify="left",
    ).grid(row=row, column=0, columnspan=2, sticky="w", **pad)
    row += 1

    # ==== Tab: Manajemen Model (download/hapus model Whisper lokal) ====

    row = 0
    frame = tab_models

    ttk.Label(
        frame, text=t("models_intro"), foreground="gray", justify="left", wraplength=480,
    ).grid(row=row, column=0, columnspan=4, sticky="w", **pad)
    row += 1

    ttk.Label(
        frame, text=t("models_compat_note"), foreground="#946c00", justify="left", wraplength=480,
    ).grid(row=row, column=0, columnspan=4, sticky="w", **pad)
    row += 1

    ttk.Separator(frame, orient="horizontal").grid(row=row, column=0, columnspan=4, sticky="ew", padx=10, pady=(2, 4))
    row += 1

    # Its own grid container (not just "the next grid row of `frame`") so
    # rows added later (when a custom model is downloaded) only grow this
    # one cell - they can never collide with the "add custom model" form
    # placed below it, which is positioned by `frame`'s own row numbers.
    table_container = ttk.Frame(frame)
    table_container.grid(row=row, column=0, columnspan=4, sticky="w")
    row += 1

    ttk.Label(table_container, text=t("models_col_model"), font=("Segoe UI", 9, "bold")).grid(row=0, column=0, sticky="w", **pad)
    ttk.Label(table_container, text=t("models_col_size"), font=("Segoe UI", 9, "bold")).grid(row=0, column=1, sticky="w", **pad)
    ttk.Label(table_container, text=t("models_col_status"), font=("Segoe UI", 9, "bold")).grid(row=0, column=2, sticky="w", **pad)

    _model_widgets = {}  # model id -> {"size_var", "status_var", "download_btn", "delete_btn"}
    _table_row = [1]  # row 0 is the header above
    # Recommended models + whatever custom HF repo ids were added earlier
    # (persisted in cfg["custom_models"]) all show up in the same table,
    # keyed by their engine name so download/delete/switch all share one
    # code path regardless of which list a model came from.
    custom_models = list(cfg.get("custom_models", []))

    def _model_label(model):
        return t(model["label_key"]) if model.get("label_key") else model["label_text"]

    def _refresh_model_row(model):
        widgets = _model_widgets.get(model["id"])
        if widgets is None:
            return
        status = model_catalog.model_status(model["cache_repo_id"])
        if status["downloaded"]:
            size_mb = status["size_mb"] or model["approx_size_mb"]
            widgets["size_var"].set(f"{size_mb:.0f} MB" if size_mb else "?")
            widgets["status_var"].set(t("models_downloaded"))
            widgets["download_btn"].config(state="disabled")
            widgets["delete_btn"].config(state="normal")
        else:
            widgets["size_var"].set(f"~{model['approx_size_mb']} MB" if model["approx_size_mb"] else "?")
            widgets["status_var"].set(t("models_not_downloaded"))
            widgets["download_btn"].config(state="normal")
            widgets["delete_btn"].config(state="disabled" if not model.get("is_custom") else "normal")

    def _on_download(model, use_after=False):
        widgets = _model_widgets[model["id"]]
        widgets["status_var"].set(f"{t('models_downloading')} 0%")
        widgets["download_btn"].config(state="disabled")
        widgets["delete_btn"].config(state="disabled")

        def on_done():
            def _finish():
                _refresh_model_row(model)
                if use_after and on_switch_engine:
                    on_switch_engine(model["engine"])
                    messagebox.showinfo("VoiceType", t("models_custom_added"), parent=top)
            top.after(0, _finish)

        def on_error(e):
            def _show():
                messagebox.showerror(
                    "VoiceType", f"{t('models_download_failed')}: {e}", parent=top,
                )
                _refresh_model_row(model)
            top.after(0, _show)

        def on_progress(percent):
            def _update():
                if widgets["status_var"].get().startswith(t("models_downloading")):
                    widgets["status_var"].set(f"{t('models_downloading')} {percent:.0f}%")
            try:
                top.after(0, _update)
            except Exception:
                pass  # window was destroyed mid-download

        model_catalog.download_model_async(model["repo_id"], on_done, on_error, on_progress)

    def _on_delete(model):
        if not messagebox.askyesno(
            "VoiceType", f"{t('models_btn_delete')}: {_model_label(model)}?", parent=top,
        ):
            return
        try:
            model_catalog.delete_model(model["cache_repo_id"])
        except Exception as e:
            messagebox.showerror("VoiceType", str(e), parent=top)
        if model.get("is_custom"):
            if model["repo_id"] in custom_models:
                custom_models.remove(model["repo_id"])
            try:
                update_list_value("custom_models", custom_models)
            except Exception as e:
                messagebox.showerror("VoiceType", str(e), parent=top)
            for widget in _model_widgets.pop(model["id"]).values():
                try:
                    widget.destroy()
                except AttributeError:
                    pass  # a StringVar, not a widget
        else:
            _refresh_model_row(model)

    def _add_model_row(model):
        r = _table_row[0]
        name_label = ttk.Label(table_container, text=_model_label(model))
        name_label.grid(row=r, column=0, sticky="w", **pad)
        size_var = tk.StringVar(value="")
        size_label = ttk.Label(table_container, textvariable=size_var, foreground="gray")
        size_label.grid(row=r, column=1, sticky="w", **pad)
        status_var = tk.StringVar(value="")
        status_label = ttk.Label(table_container, textvariable=status_var)
        status_label.grid(row=r, column=2, sticky="w", **pad)
        btn_cell = ttk.Frame(table_container)
        btn_cell.grid(row=r, column=3, sticky="w", **pad)
        download_btn = ttk.Button(btn_cell, text=t("models_btn_download"), command=lambda m=model: _on_download(m))
        download_btn.pack(side="left")
        delete_btn = ttk.Button(btn_cell, text=t("models_btn_delete"), command=lambda m=model: _on_delete(m))
        delete_btn.pack(side="left", padx=(4, 0))
        _model_widgets[model["id"]] = {
            "size_var": size_var, "status_var": status_var,
            "download_btn": download_btn, "delete_btn": delete_btn,
            "_name_label": name_label, "_size_label": size_label,
            "_status_label": status_label, "_btn_cell": btn_cell,
        }
        _table_row[0] += 1
        _refresh_model_row(model)

    for _model in model_catalog.MODELS:
        _add_model_row(_model)
    for _model in model_catalog.custom_entries(cfg):
        _add_model_row(_model)

    ttk.Separator(frame, orient="horizontal").grid(row=row, column=0, columnspan=4, sticky="ew", padx=10, pady=(6, 4))
    row += 1

    ttk.Label(frame, text=t("models_custom_title"), font=("Segoe UI", 9, "bold")).grid(
        row=row, column=0, columnspan=4, sticky="w", **pad,
    )
    row += 1

    custom_repo_var = tk.StringVar(value="")
    custom_cell = ttk.Frame(frame)
    custom_cell.grid(row=row, column=0, columnspan=4, sticky="w", **pad)
    ttk.Entry(custom_cell, textvariable=custom_repo_var, width=40).pack(side="left")

    def _on_add_custom():
        repo_id = custom_repo_var.get().strip()
        # Accept a pasted huggingface.co URL, not just a bare repo id.
        repo_id = repo_id.removeprefix("https://huggingface.co/").removeprefix("http://huggingface.co/").strip("/")
        if not repo_id:
            return
        if repo_id not in custom_models:
            custom_models.append(repo_id)
            try:
                update_list_value("custom_models", custom_models)
            except Exception as e:
                messagebox.showerror("VoiceType", str(e), parent=top)
                return
        custom_repo_var.set("")
        model = model_catalog.custom_entries({"custom_models": [repo_id]})[0]
        if model["id"] not in _model_widgets:
            _add_model_row(model)
        _on_download(model, use_after=True)

    ttk.Button(custom_cell, text=t("models_btn_add"), command=_on_add_custom).pack(side="left", padx=(6, 0))
    row += 1

    ttk.Label(
        frame, text=t("models_custom_hint"), foreground="gray", justify="left", wraplength=480,
    ).grid(row=row, column=0, columnspan=4, sticky="w", **pad)
    row += 1

    # ==== Tab: Log & Backup ====

    row = 0
    frame = tab_backup

    ttk.Label(frame, text=t("log_rotation")).grid(row=row, column=0, sticky="w", **pad)
    log_rotation_cell = ttk.Frame(frame)
    log_rotation_cell.grid(row=row, column=1, sticky="w", **pad)
    ttk.Label(log_rotation_cell, text=t("log_max_lines")).pack(side="left")
    log_max_lines_var = tk.StringVar(value=str(cfg.get("log_max_lines", 30_000)))
    ttk.Entry(log_rotation_cell, textvariable=log_max_lines_var, width=8).pack(side="left", padx=(4, 10))
    ttk.Label(log_rotation_cell, text=t("log_keep_lines")).pack(side="left")
    log_keep_lines_var = tk.StringVar(value=str(cfg.get("log_keep_lines", 10_000)))
    ttk.Entry(log_rotation_cell, textvariable=log_keep_lines_var, width=8).pack(side="left", padx=(4, 0))
    row += 1

    ttk.Label(
        frame, text=t("log_rotation_note"), foreground="gray", justify="left",
    ).grid(row=row, column=0, columnspan=2, sticky="w", **pad)
    row += 1

    ttk.Separator(frame, orient="horizontal").grid(row=row, column=0, columnspan=2, sticky="ew", padx=10, pady=(8, 0))
    row += 1

    def on_export():
        dest = filedialog.asksaveasfilename(
            parent=top, title=t("export_title"),
            defaultextension=".yaml", initialfile="voicetype_config_backup.yaml",
            filetypes=[(t("yaml_filter"), "*.yaml"), (t("all_files_filter"), "*.*")],
        )
        if not dest:
            return
        try:
            shutil.copy(DEFAULT_CONFIG_PATH, dest)
            messagebox.showinfo(
                "VoiceType", t("export_done", dest=dest),
                parent=top,
            )
        except OSError as e:
            messagebox.showerror("VoiceType", t("export_failed", error=e), parent=top)

    def on_import():
        src = filedialog.askopenfilename(
            parent=top, title=t("import_title"),
            filetypes=[(t("yaml_filter"), "*.yaml"), (t("all_files_filter"), "*.*")],
        )
        if not src:
            return
        if not messagebox.askyesno(
            "VoiceType",
            t("import_confirm"),
            parent=top,
        ):
            return
        try:
            shutil.copy(src, DEFAULT_CONFIG_PATH)
            messagebox.showinfo("VoiceType", t("import_done"), parent=top)
            top.destroy()
        except OSError as e:
            messagebox.showerror("VoiceType", t("import_failed", error=e), parent=top)

    io_frame = ttk.Frame(frame)
    io_frame.grid(row=row, column=0, columnspan=2, pady=(10, 0), sticky="w")
    ttk.Button(io_frame, text=t("export_settings"), command=on_export).pack(side="left", padx=5)
    ttk.Button(io_frame, text=t("import_settings"), command=on_import).pack(side="left", padx=5)

    # ==== Tab: Stats & More (used to be separate tray menu items) ====

    row = 0
    frame = tab_more

    ttk.Button(
        frame, text=t("tray_stats"),
        command=(lambda: on_show_stats()) if on_show_stats else None,
        state="normal" if on_show_stats else "disabled",
    ).grid(row=row, column=0, sticky="w", **pad)
    row += 1

    ttk.Button(
        frame, text=t("tray_compare"),
        command=(lambda: on_compare_last_chunk()) if on_compare_last_chunk else None,
        state="normal" if on_compare_last_chunk else "disabled",
    ).grid(row=row, column=0, sticky="w", **pad)
    row += 1

    ttk.Button(
        frame, text=t("tray_log"),
        command=(lambda: on_show_log()) if on_show_log else None,
        state="normal" if on_show_log else "disabled",
    ).grid(row=row, column=0, sticky="w", **pad)
    row += 1

    ttk.Button(
        frame, text=t("tray_about"),
        command=(lambda: on_show_about()) if on_show_about else None,
        state="normal" if on_show_about else "disabled",
    ).grid(row=row, column=0, sticky="w", **pad)
    row += 1

    ttk.Button(
        frame, text=t("tray_history"),
        command=(lambda: on_show_history()) if on_show_history else None,
        state="normal" if on_show_history else "disabled",
    ).grid(row=row, column=0, sticky="w", **pad)
    row += 1

    # ==== Shared Save/Cancel bar, always visible below the tabs ====

    def on_save():
        changed = {}

        new_groq_key = groq_key_var.get().strip()
        if new_groq_key != (cfg.get("groq_api_key") or ""):
            changed["groq_api_key"] = new_groq_key

        new_openai_key = openai_key_var.get().strip()
        if new_openai_key != (cfg.get("openai_api_key") or ""):
            changed["openai_api_key"] = new_openai_key

        new_openai_model = openai_model_var.get().strip()
        if new_openai_model != (cfg.get("openai_model") or "whisper-1"):
            changed["openai_model"] = new_openai_model or "whisper-1"

        new_compat_url = compat_url_var.get().strip()
        if new_compat_url != (cfg.get("openai_compat_url") or ""):
            changed["openai_compat_url"] = new_compat_url

        new_compat_key = compat_key_var.get().strip()
        if new_compat_key != (cfg.get("openai_compat_api_key") or ""):
            changed["openai_compat_api_key"] = new_compat_key

        new_compat_model = compat_model_var.get().strip()
        if new_compat_model != (cfg.get("openai_compat_model") or ""):
            changed["openai_compat_model"] = new_compat_model

        new_lang = _LANGUAGE_OPTIONS[lang_var.get()]
        if new_lang != cfg.get("language"):
            changed["language"] = new_lang

        try:
            new_chunk_silence = float(chunk_silence_var.get().strip())
            if new_chunk_silence <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("VoiceType", t("save_failed", error=t("chunk_silence_timeout")), parent=top)
            return
        if new_chunk_silence != cfg.get("chunk_silence_timeout", 0.45):
            changed["chunk_silence_timeout"] = new_chunk_silence

        new_hotkey = hotkey_var.get().strip()
        if new_hotkey and new_hotkey != t("not_set") and new_hotkey != cfg.get("hotkey"):
            changed["hotkey"] = new_hotkey

        new_undo_hotkey = undo_hotkey_var.get().strip()
        new_undo_hotkey = None if new_undo_hotkey in ("", t("not_set")) else new_undo_hotkey
        if new_undo_hotkey != cfg.get("undo_hotkey"):
            changed["undo_hotkey"] = new_undo_hotkey

        new_hold_key = hold_key_var.get().strip()
        new_hold_key = None if new_hold_key in ("", t("not_set")) else new_hold_key
        if new_hold_key != cfg.get("push_to_talk_key"):
            changed["push_to_talk_key"] = new_hold_key

        new_hold_mouse = hold_mouse_var.get().strip()
        new_hold_mouse = None if new_hold_mouse in ("", t("not_set")) else new_hold_mouse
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

        new_output_mode = _OUTPUT_MODE_OPTIONS[output_mode_var.get()]
        if new_output_mode != cfg.get("dictation_output_mode", "direct_typing"):
            changed["dictation_output_mode"] = new_output_mode

        new_llm_mode = _LLM_MODE_OPTIONS[llm_mode_var.get()]
        if new_llm_mode != cfg.get("llm_mode", "original"):
            changed["llm_mode"] = new_llm_mode

        new_prompt = prompt_text.get("1.0", "end").rstrip("\n")
        if new_prompt != (cfg.get("llm_paraphrase_prompt") or ""):
            changed["llm_paraphrase_prompt"] = new_prompt

        if commands != cfg.get("voice_commands", {}):
            changed["voice_commands"] = dict(commands)

        new_vocabulary = [
            line.strip() for line in vocabulary_text.get("1.0", "end").splitlines() if line.strip()
        ]
        if new_vocabulary != cfg.get("vocabulary", []):
            changed["vocabulary"] = new_vocabulary

        try:
            new_log_max_lines = int(log_max_lines_var.get().strip())
            new_log_keep_lines = int(log_keep_lines_var.get().strip())
            if new_log_max_lines <= 0 or new_log_keep_lines <= 0 or new_log_keep_lines >= new_log_max_lines:
                raise ValueError
        except ValueError:
            messagebox.showerror("VoiceType", t("save_failed", error=t("log_rotation")), parent=top)
            return
        if new_log_max_lines != cfg.get("log_max_lines", 30_000):
            changed["log_max_lines"] = new_log_max_lines
        if new_log_keep_lines != cfg.get("log_keep_lines", 10_000):
            changed["log_keep_lines"] = new_log_keep_lines

        try:
            for key, value in changed.items():
                if key == "voice_commands":
                    update_voice_commands(value)
                elif key in ("vocabulary", "custom_models"):
                    update_list_value(key, value)
                else:
                    update_config_value(key, value)
        except Exception as e:
            messagebox.showerror("VoiceType", t("save_failed", error=e), parent=top)
            return

        top.destroy()
        if changed:
            on_saved(changed)

    button_frame = ttk.Frame(top)
    button_frame.pack(pady=10)
    ttk.Button(button_frame, text=t("save_all"), command=on_save).pack(side="left", padx=5)
    ttk.Button(button_frame, text=t("cancel_no_save"), command=top.destroy).pack(side="left", padx=5)

    top.update_idletasks()
    top.lift()
    top.focus_force()
    return top
