"""Minimal ID/EN UI translation table for the settings window. Call
set_language() once (on load, and again whenever the user flips the
switch) then use t(key) to look text up. Falls back to the key itself
if either language or key is missing, so a missing translation never
crashes the UI."""

_STRINGS = {
    "settings_title": {"id": "VoiceType - Pengaturan", "en": "VoiceType - Settings"},
    "tab_api": {"id": "Engine & API", "en": "Engine & API"},
    "tab_hotkey": {"id": "Hotkey", "en": "Hotkey"},
    "tab_dictation": {"id": "Dikte", "en": "Dictation"},
    "tab_llm": {"id": "LLM", "en": "LLM"},
    "tab_commands": {"id": "Perintah Suara", "en": "Voice Commands"},
    "tab_backup": {"id": "Log & Backup", "en": "Log & Backup"},
    "tab_more": {"id": "Statistik & Lainnya", "en": "Stats & More"},
    "groq_api_key": {"id": "Groq API key:", "en": "Groq API key:"},
    "get_my_api_key": {"id": "Ambil API key", "en": "Get my API key"},
    "openai_api_key": {"id": "OpenAI API key:", "en": "OpenAI API key:"},
    "openai_model": {"id": "Model OpenAI:", "en": "OpenAI model:"},
    "openai_compat_url": {"id": "URL OpenAI-compatible:", "en": "OpenAI-compatible URL:"},
    "openai_compat_key": {"id": "API key OpenAI-compatible:", "en": "OpenAI-compatible API key:"},
    "openai_compat_model": {"id": "Model OpenAI-compatible:", "en": "OpenAI-compatible model:"},
    "language_stt": {"id": "Bahasa pengenalan suara:", "en": "Speech-recognition language:"},
    "chunk_silence_timeout": {
        "id": "Jeda sebelum teks diketik (detik):",
        "en": "Pause before text is typed (seconds):",
    },
    "chunk_silence_timeout_note": {
        "id": "Makin kecil = teks muncul makin cepat setelah berhenti bicara sejenak,\n"
              "tapi makin gampang motong kalimat di jeda natural (koma, mikir sebentar).",
        "en": "Smaller = text appears faster after a brief pause,\n"
              "but more likely to cut sentences at a natural pause (comma, thinking).",
    },
    "lang_id": {"id": "Indonesia (id)", "en": "Indonesian (id)"},
    "lang_en": {"id": "English (en)", "en": "English (en)"},
    "lang_auto": {"id": "Auto-detect (campur, lebih lambat)", "en": "Auto-detect (mixed, slower)"},
    "toggle_group": {
        "id": "Mode toggle (tekan sekali mulai, tekan lagi berhenti)",
        "en": "Toggle mode (press once to start, press again to stop)",
    },
    "hold_group": {
        "id": "Mode hold-to-talk (tahan untuk bicara, lepas = berhenti)",
        "en": "Hold-to-talk mode (hold to speak, release = stop)",
    },
    "keyboard": {"id": "Keyboard:", "en": "Keyboard:"},
    "keyboard_undo": {"id": "Keyboard (undo chunk terakhir):", "en": "Keyboard (undo last chunk):"},
    "mouse": {"id": "Mouse:", "en": "Mouse:"},
    "assign": {"id": "Assign", "en": "Assign"},
    "not_set": {"id": "(belum di-set)", "en": "(not set)"},
    "assign_note": {
        "id": "Klik \"Assign\" lalu langsung tekan tombol/klik yang diinginkan (tidak perlu diketik).\n"
              "Semua perubahan di atas langsung aktif tanpa restart app.",
        "en": "Click \"Assign\" then press the key/click you want directly (no typing needed).\n"
              "All changes above take effect immediately, no app restart needed.",
    },
    "cleanup_newline": {
        "id": "Enter otomatis tiap mulai bicara baru (push-to-talk/hotkey)",
        "en": "Auto Enter every time a new speaking session starts (push-to-talk/hotkey)",
    },
    "cleanup_stutter": {
        "id": "Hapus kata yang terucap gagap/berulang (\"saya saya\" -> \"saya\")",
        "en": "Remove stuttered/repeated words (\"I I\" -> \"I\")",
    },
    "cleanup_numbers": {
        "id": "Konversi angka yang diucapkan jadi digit (\"dua ribu\" -> \"2000\")",
        "en": "Convert spoken numbers to digits (\"two thousand\" -> \"2000\")",
    },
    "llm_result": {"id": "Hasil teks:", "en": "Text result:"},
    "llm_original": {"id": "Teks asli (original)", "en": "Original text"},
    "llm_autocorrect": {"id": "Auto-correct (LLM, pembetulan minim)", "en": "Auto-correct (LLM, minimal edits)"},
    "llm_paraphrase": {"id": "Parafrase (LLM)", "en": "Paraphrase (LLM)"},
    "llm_prompt": {"id": "Prompt parafrase:", "en": "Paraphrase prompt:"},
    "llm_note": {
        "id": "Auto-correct dan parafrase memakai url/apikey/model OpenAI-compatible di atas.",
        "en": "Auto-correct and paraphrase both use the OpenAI-compatible url/apikey/model above.",
    },
    "voice_commands": {"id": "Kata kode suara:", "en": "Voice command words:"},
    "add": {"id": "Tambah", "en": "Add"},
    "edit": {"id": "Edit", "en": "Edit"},
    "remove": {"id": "Hapus", "en": "Remove"},
    "cmd_note": {
        "id": "Tambah/Edit/Hapus di atas hanya mengubah daftar di layar ini -\n"
              "klik \"Simpan semua pengaturan\" di bawah supaya benar-benar tersimpan.",
        "en": "Add/Edit/Remove above only change the on-screen list -\n"
              "click \"Save all settings\" below to actually save them.",
    },
    "cmd_dialog_title": {"id": "Kata kode suara", "en": "Voice command word"},
    "cmd_phrase_label": {"id": "Ucapkan (phrase):", "en": "Say (phrase):"},
    "cmd_action_label": {
        "id": "Aksi (contoh: enter, ., ,, ?, !, space,\nbackspace, tab, ctrl+backspace):",
        "en": "Action (e.g.: enter, ., ,, ?, !, space,\nbackspace, tab, ctrl+backspace):",
    },
    "ok": {"id": "OK", "en": "OK"},
    "cancel": {"id": "Batal", "en": "Cancel"},
    "cmd_empty_error": {
        "id": "Phrase dan aksi tidak boleh kosong.",
        "en": "Phrase and action must not be empty.",
    },
    "save_all": {"id": "Simpan semua pengaturan", "en": "Save all settings"},
    "cancel_no_save": {"id": "Batal (tutup tanpa simpan)", "en": "Cancel (close without saving)"},
    "save_failed": {"id": "Gagal menyimpan: {error}", "en": "Failed to save: {error}"},
    "export_settings": {"id": "Export Settings...", "en": "Export Settings..."},
    "import_settings": {"id": "Import Settings...", "en": "Import Settings..."},
    "export_title": {"id": "Export config", "en": "Export config"},
    "import_title": {"id": "Import config", "en": "Import config"},
    "yaml_filter": {"id": "YAML", "en": "YAML"},
    "all_files_filter": {"id": "Semua file", "en": "All files"},
    "export_done": {
        "id": "Config diexport ke {dest}.\n\nFile ini berisi API key kamu - simpan dengan aman.",
        "en": "Config exported to {dest}.\n\nThis file contains your API keys - keep it safe.",
    },
    "export_failed": {"id": "Gagal export: {error}", "en": "Failed to export: {error}"},
    "import_confirm": {
        "id": "Ini akan menimpa config.yaml saat ini. Lanjutkan?\n\n"
              "Aplikasi perlu di-restart setelah ini agar semua pengaturan terpakai.",
        "en": "This will overwrite the current config.yaml. Continue?\n\n"
              "The app needs to be restarted afterwards for all settings to take effect.",
    },
    "import_done": {"id": "Config diimport. Silakan restart VoiceType.", "en": "Config imported. Please restart VoiceType."},
    "import_failed": {"id": "Gagal import: {error}", "en": "Failed to import: {error}"},

    "dictation_output": {"id": "Output dictation:", "en": "Dictation output:"},
    "output_direct_typing": {
        "id": "Ketik langsung ke app aktif (+ tampil di jendela Live Caption)",
        "en": "Type directly into active app (+ shown in Live Caption window)",
    },
    "output_caption_only": {
        "id": "Hanya di jendela Live Caption (copy manual ke app lain)",
        "en": "Live Caption window only (copy manually to another app)",
    },
    "output_clipboard": {
        "id": "Hanya di jendela Live Caption + otomatis copy ke clipboard",
        "en": "Live Caption window only + auto-copy to clipboard",
    },
    "log_rotation": {"id": "Rotasi log:", "en": "Log rotation:"},
    "log_max_lines": {"id": "Potong log kalau lebih dari (baris):", "en": "Trim log once over (lines):"},
    "log_keep_lines": {"id": "Sisakan (baris):", "en": "Keep (lines):"},
    "log_rotation_note": {
        "id": "Berlaku mulai dari penulisan log berikutnya (tidak langsung memotong log yang sudah ada).",
        "en": "Applies from the next log write onward (doesn't immediately trim the existing log).",
    },

    "log_title": {"id": "VoiceType - Log", "en": "VoiceType - Log"},
    "log_show": {"id": "Tampilkan", "en": "Show"},
    "log_last_lines": {"id": "baris terakhir", "en": "last lines"},
    "refresh": {"id": "Refresh", "en": "Refresh"},
    "close": {"id": "Tutup", "en": "Close"},

    "tray_engine": {"id": "Engine", "en": "Engine"},
    "tray_settings": {"id": "Settings...", "en": "Settings..."},
    "tray_stats": {"id": "Statistik hari ini...", "en": "Today's stats..."},
    "tray_compare": {"id": "Bandingkan chunk terakhir...", "en": "Compare last chunk..."},
    "tray_log": {"id": "Lihat log...", "en": "View log..."},
    "tray_about": {"id": "Tentang...", "en": "About..."},
    "tray_quit": {"id": "Keluar", "en": "Quit"},
    "tray_listening": {"id": "Mendengarkan", "en": "Listening"},
    "tray_not_listening": {"id": "Tidak mendengarkan", "en": "Not listening"},
    "tray_fallback_suffix": {"id": " (fallback: {engine})", "en": " (fallback: {engine})"},

    "engine_whisper_small": {"id": "Whisper Small (offline, cepat)", "en": "Whisper Small (offline, fast)"},
    "engine_whisper_medium": {"id": "Whisper Medium (offline, lebih akurat)", "en": "Whisper Medium (offline, more accurate)"},
    "engine_whisper_large_gpu": {"id": "Whisper Large-v3-turbo (offline, GPU NVIDIA)", "en": "Whisper Large-v3-turbo (offline, NVIDIA GPU)"},
    "engine_whisper_large_v3_cpu": {"id": "Whisper Large-v3 (offline, CPU, paling akurat & paling berat)", "en": "Whisper Large-v3 (offline, CPU, most accurate & heaviest)"},
    "engine_whisper_distil_large_v3": {"id": "Distil-Whisper Large-v3 (offline, CPU, lebih cepat dari Medium)", "en": "Distil-Whisper Large-v3 (offline, CPU, faster than Medium)"},
    "engine_groq": {"id": "Groq Cloud (online, tercepat)", "en": "Groq Cloud (online, fastest)"},
    "engine_openai": {"id": "OpenAI Whisper (online, berbayar)", "en": "OpenAI Whisper (online, paid)"},
    "engine_openai_compatible": {"id": "OpenAI-compatible (custom URL)", "en": "OpenAI-compatible (custom URL)"},
    "model_small": {"id": "Whisper Small", "en": "Whisper Small"},
    "model_medium": {"id": "Whisper Medium", "en": "Whisper Medium"},
    "model_large_v3_turbo": {"id": "Whisper Large-v3-turbo (GPU)", "en": "Whisper Large-v3-turbo (GPU)"},
    "model_large_v3": {"id": "Whisper Large-v3 (CPU)", "en": "Whisper Large-v3 (CPU)"},
    "model_distil_large_v3": {"id": "Distil-Whisper Large-v3 (CPU)", "en": "Distil-Whisper Large-v3 (CPU)"},
    "tab_models": {"id": "Manajemen Model", "en": "Model Management"},
    "models_intro": {
        "id": "Download model lokal lebih dulu di sini supaya tidak menunggu saat mulai dikte. Model yang sudah di-download tersimpan permanen sampai kamu hapus sendiri.",
        "en": "Download local models here ahead of time so you don't wait mid-dictation. A downloaded model stays cached until you delete it yourself.",
    },
    "models_col_model": {"id": "Model", "en": "Model"},
    "models_col_size": {"id": "Ukuran", "en": "Size"},
    "models_col_status": {"id": "Status", "en": "Status"},
    "models_downloaded": {"id": "Sudah di-download", "en": "Downloaded"},
    "models_not_downloaded": {"id": "Belum di-download", "en": "Not downloaded"},
    "models_downloading": {"id": "Sedang download...", "en": "Downloading..."},
    "models_btn_download": {"id": "Download", "en": "Download"},
    "models_btn_delete": {"id": "Hapus", "en": "Delete"},
    "models_download_failed": {"id": "Download gagal", "en": "Download failed"},
    "models_download_done": {"id": "Download selesai", "en": "Download finished"},
    "models_compat_note": {
        "id": "Hanya model Whisper format CTranslate2 (dibuat dengan ct2-transformers-converter, biasanya repo HuggingFace bernama \"Systran/faster-whisper-*\" atau \"Systran/faster-distil-whisper-*\") yang kompatibel di sini - bukan checkpoint Whisper/OpenAI mentah, dan BUKAN model non-Whisper seperti NVIDIA Parakeet/Qwen3-ASR/Nemotron (beda runtime, belum didukung VoiceType).",
        "en": "Only CTranslate2-format Whisper models work here (built with ct2-transformers-converter, usually a HuggingFace repo named \"Systran/faster-whisper-*\" or \"Systran/faster-distil-whisper-*\") - not a raw Whisper/OpenAI checkpoint, and NOT a non-Whisper model like NVIDIA Parakeet/Qwen3-ASR/Nemotron (different runtime, not yet supported by VoiceType).",
    },
    "models_custom_title": {"id": "Tambah model custom", "en": "Add a custom model"},
    "models_custom_hint": {
        "id": "Repo id HuggingFace model Whisper CTranslate2, mis. Systran/faster-whisper-large-v3",
        "en": "HuggingFace repo id of a CTranslate2 Whisper model, e.g. Systran/faster-whisper-large-v3",
    },
    "models_btn_add": {"id": "Download & Pakai", "en": "Download & Use"},
    "models_custom_added": {"id": "Model custom ditambahkan & sedang dipakai", "en": "Custom model added & now active"},
    "models_custom_remove_confirm": {"id": "Hapus model custom ini dari daftar?", "en": "Remove this custom model from the list?"},
    "vocabulary_label": {"id": "Vocabulary (nama/istilah)", "en": "Vocabulary (names/terms)"},
    "history_title": {"id": "VoiceType - Riwayat Dikte", "en": "VoiceType - Dictation History"},
    "history_search": {"id": "Cari:", "en": "Search:"},
    "history_retention": {"id": "Simpan (hari):", "en": "Keep (days):"},
    "history_retention_invalid": {"id": "Jumlah hari harus angka positif", "en": "Days must be a positive number"},
    "history_copy": {"id": "Copy", "en": "Copy"},
    "history_delete": {"id": "Hapus", "en": "Delete"},
    "history_clear_all": {"id": "Hapus Semua", "en": "Clear All"},
    "history_clear_confirm": {"id": "Hapus semua riwayat dikte? Tidak bisa dibatalkan.", "en": "Clear all dictation history? This cannot be undone."},
    "tray_history": {"id": "Riwayat Dikte...", "en": "Dictation History..."},
    "vocabulary_note": {
        "id": "Satu nama/istilah per baris (nama orang, singkatan, jargon). Dikirim ke engine sebagai petunjuk konteks di setiap chunk, supaya kata-kata ini lebih sering terdengar benar.",
        "en": "One name/term per line (person names, abbreviations, jargon). Sent to the engine as a context hint on every chunk, so these words are more likely transcribed correctly.",
    },

    "caption_title": {"id": "VoiceType - Live Caption", "en": "VoiceType - Live Caption"},
    "caption_copy": {"id": "Copy ke clipboard", "en": "Copy to clipboard"},
    "caption_clear": {"id": "Bersihkan", "en": "Clear"},
    "caption_lamp_listening": {"id": "Mendengarkan", "en": "Listening"},
    "caption_lamp_processing": {"id": "Proses chunk", "en": "Processing chunk"},
    "caption_lamp_llm": {"id": "Kirim ke LLM", "en": "Sending to LLM"},
    "caption_settings": {"id": "Pengaturan...", "en": "Settings..."},
}

_current_language = "id"


def set_language(lang: str) -> None:
    global _current_language
    _current_language = lang if lang in ("id", "en") else "id"


def get_language() -> str:
    return _current_language


def t(key: str, **kwargs) -> str:
    entry = _STRINGS.get(key)
    if entry is None:
        return key
    text = entry.get(_current_language, entry.get("id", key))
    return text.format(**kwargs) if kwargs else text
