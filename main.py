"""VoiceType - voice-driven keyboard replacement.

Two ways to control a listening session:
1. Toggle: press the hotkey (default Ctrl+Alt+V) to start, press it again
   to stop.
2. Hold (walkie-talkie style): hold down a key (default: Space) and/or a
   mouse button combo - the session runs only while held.

Within a session, audio is cut into short chunks on brief pauses and each
chunk is transcribed & typed as soon as it's ready - so text appears
progressively while you keep talking, instead of only after you stop the
whole session. Say the configured voice commands (e.g. "EO") anywhere in
a chunk to trigger Enter or other keys instead of typing them literally.
"""
import os
import sys

if getattr(sys, "frozen", False):
    # Point huggingface_hub's cache at a folder next to the .exe (pre-
    # populated by build.ps1 with whisper_small) instead of the user's
    # profile cache, so the build works offline right out of the box and
    # stays portable if the dist\VoiceType folder is copied elsewhere.
    os.environ.setdefault("HF_HOME", os.path.join(os.path.dirname(sys.executable), "_models"))

import threading
import time
import tkinter as tk

import numpy as np
from pynput import keyboard, mouse

from voicetype.config import load_config, update_config_value
from voicetype.engines import build_engine
from voicetype.audio import LiveRecorder
from voicetype.commands import parse, split_dangling_prefix, TypeText, PressKey
from voicetype.dictation import remove_stutter, apply_capitalization
from voicetype.numbers_id import convert_number_words
from voicetype import llm
from voicetype.app_log import log, configure_rotation
from voicetype.transcript_log import log_transcript
from voicetype import stats
from voicetype import history
from voicetype.version import get_about_text
from voicetype.typer import execute, count_typed_chars, undo_chars
from voicetype.tray import TrayApp, engine_label, ENGINE_LABEL_KEYS
from voicetype.settings_window import open_settings_window
from voicetype.live_caption_window import open_live_caption_window, apply_tokens as apply_caption_tokens
from voicetype.result_window import show_text_result

_MOUSE_BUTTONS = {
    "left": mouse.Button.left,
    "right": mouse.Button.right,
    "middle": mouse.Button.middle,
}

# Below this RMS level, audio is treated as silence and skipped entirely -
# this is one of the things that stops Whisper from hallucinating phrases
# like "Terima kasih" out of near-silent/noise-only recordings.
MIN_SPEECH_RMS = 0.0015

# Minimum chunk length (seconds) to bother transcribing at all. Very short
# blips (breath, mic bump, a brief noise) are what most commonly produce
# hallucinated filler phrases - real speech is almost never this short.
MIN_SPEECH_SECONDS = 0.6

# Common Whisper hallucination phrases that tend to appear out of silence,
# breath noise, or background noise - especially at the end of a recording.
# Matched case-insensitively against the whole chunk's transcript.
HALLUCINATION_PHRASES = {
    "terima kasih", "terima kasih telah menonton", "terima kasih banyak",
    "terima kasih kembali", "makasih", "thank you for watching",
    "thanks for watching", "subscribe", "oke", "ok",
}

# If transcribing fails on the current engine (network error for groq,
# out-of-memory/model error for whisper_medium, etc.), automatically fall
# back to a lighter/safer engine instead of silently dropping every chunk.
# whisper_small has no further fallback - it's the safety net.
ENGINE_FALLBACK = {
    "groq": "whisper_small",
    "openai": "whisper_small",
    "whisper_medium": "whisper_small",
    "whisper_large_gpu": "whisper_small",
}

# After an automatic fallback, don't hammer the preferred engine on every
# single session start - only retry switching back to it this often.
REVERT_COOLDOWN_SECONDS = 60.0


class VoiceTypeApp:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.is_recording = False
        self._lock = threading.Lock()

        log(f"[VoiceType] Memuat engine: {cfg['engine']} ...")
        self.engine = build_engine(cfg)
        log("[VoiceType] Engine siap.")

        if cfg.get("auto_calibrate_mic", True):
            self._calibrate_mic()

        self.recorder = LiveRecorder(
            device=cfg.get("input_device"),
            vad_threshold=cfg.get("vad_threshold", 0.012),
            chunk_silence_timeout=cfg.get("chunk_silence_timeout", 0.45),
            chunk_max_seconds=cfg.get("chunk_max_seconds", 8.0),
        )
        self.tray = TrayApp(
            on_quit=self._quit,
            on_switch_engine=self.switch_engine,
            get_current_engine=lambda: self.cfg.get("engine"),
            on_open_settings=self.open_settings,
        )
        self._quitting = False
        self._engine_lock = threading.Lock()
        self._settings_open = False
        self._hotkey_listener = None
        self._tk_root = None  # created on the main thread in run()

        # The "Live Caption" window: mic gauge + waveform + stats +
        # caption text, all in one window. Stays open across recording
        # sessions (a running scratchpad the user edits/copies from), so
        # it's only ever created once and torn down when the user closes
        # it themselves.
        self._caption_window = None
        self._caption_text = None

        # Set while a chunk is actually in flight to the transcription
        # engine (dict; see live_caption_window.open_live_caption_window's
        # get_processing docstring), None when idle - lets the caption
        # window show a "still working" indicator instead of going
        # silent during a slow cloud request.
        self._processing_status = None

        # Live-status fields shown as indicator lamps in the caption
        # window: whether a chunk is currently being sent to the LLM
        # (paraphrase/autocorrect), and a short "chunk #N (antrian: M)"
        # label set while _process() is running on a chunk.
        self._llm_waiting = False
        self._chunk_seq = 0
        self._chunk_progress_text = ""

        # Last bit of raw transcript text from this session, passed back
        # to the engine as a "prompt"/initial_prompt hint on the next
        # chunk - each chunk is still transcribed independently (no audio
        # carries over), but this gives the model a bit of the preceding
        # sentence as context instead of guessing a short clip completely
        # blind, which is a common cause of garbled/cut-off chunk starts.
        self._session_context = ""

        self._pressed_mouse_buttons: set = set()
        self._mouse_combo = self._parse_mouse_combo(cfg.get("push_to_talk_mouse_button"))

        # The engine the user actually wants (set on manual tray switch /
        # settings save). self.cfg["engine"] can temporarily differ from
        # this while an automatic fallback is active.
        self._preferred_engine = cfg.get("engine")
        self._last_revert_attempt = 0.0

        # How many characters/keypresses the last chunk inserted, so the
        # undo hotkey can remove exactly that much (single-level undo).
        self._last_chunk_char_count = 0

        # Text held back because it looked like the start of a multi-word
        # voice command (e.g. "hh") that got cut off by a streaming chunk
        # boundary right before the rest of the phrase ("enter") was
        # said - prepended to the next chunk instead of typed literally.
        self._pending_prefix = ""

        # Whether the next bit of typed text should start with a capital
        # letter - true at the start of a session and after ".", "!", "?"
        # or Enter; threaded across chunks of the same session.
        self._capitalize_next = True
        self._active_mode = None  # "toggle", "hold", or "mouse" - which control started the current/last session

        # Whether a recording session has already happened since the app
        # started - used to skip the auto-newline before the very first
        # session (nothing to separate from yet).
        self._had_previous_session = False

        # Raw audio of the last processed chunk, kept so it can be
        # re-transcribed with a different engine for comparison (tray ->
        # "Bandingkan chunk terakhir...") without having to speak again.
        self._last_chunk_audio = None
        self._last_chunk_sample_rate = 16000
        self._last_chunk_text = ""

    def _calibrate_mic(self):
        """Records ~1s of ambient silence at startup and, if the mic turns
        out to be much quieter than the configured vad_threshold (the
        "mic never triggers detection" failure mode), lowers it to fit.

        Deliberately asymmetric: never auto-RAISES the threshold. A noisy
        reading just means the room/mic was noisy for that one second
        (fan, click, transient) - raising the threshold on that basis
        risks recreating the exact "nothing gets detected" bug this exists
        to fix, just from the other direction, and a too-low threshold's
        downside (occasional hallucinated chunk) is already covered by
        HALLUCINATION_PHRASES/MIN_SPEECH_SECONDS."""
        try:
            from voicetype.audio import measure_noise_floor
            noise_floor = measure_noise_floor(device=self.cfg.get("input_device"), duration=1.0)
        except Exception as e:
            log(f"[VoiceType] Kalibrasi mic dilewati (gagal mengakses mic: {e})")
            return

        current_threshold = self.cfg.get("vad_threshold", 0.002)
        new_threshold = max(noise_floor * 4.0, 0.0008)

        # Only lower it, and only if it's meaningfully (>2x) lower - small
        # differences, or a noise floor suggesting a HIGHER threshold,
        # aren't acted on automatically.
        if current_threshold > 0 and new_threshold < current_threshold / 2.0:
            new_min_speech_rms = round(new_threshold * 0.75, 5)
            log(
                f"[VoiceType] Kalibrasi mic: noise floor={noise_floor:.5f}, "
                f"vad_threshold {current_threshold:.5f} -> {new_threshold:.5f}"
            )
            self.cfg["vad_threshold"] = new_threshold
            self.cfg["min_speech_rms"] = new_min_speech_rms
            try:
                update_config_value("vad_threshold", new_threshold)
                update_config_value("min_speech_rms", new_min_speech_rms)
            except Exception as e:
                log(f"[VoiceType] Gagal menyimpan hasil kalibrasi: {e}")
        else:
            log(f"[VoiceType] Kalibrasi mic: noise floor={noise_floor:.5f}, threshold saat ini sudah cocok.")

    @staticmethod
    def _parse_mouse_combo(spec):
        """spec is e.g. "left", "left+right", or None. Returns a frozenset of
        mouse.Button, or None if disabled."""
        if not spec:
            return None
        names = [p.strip().lower() for p in str(spec).split("+")]
        buttons = {_MOUSE_BUTTONS[n] for n in names if n in _MOUSE_BUTTONS}
        return frozenset(buttons) if buttons else None

    # ---- toggle mode (hotkey) ----

    def toggle_listening(self):
        with self._lock:
            if self.is_recording:
                self._stop_and_transcribe()
            else:
                self._active_mode = "toggle"
                self._start_recording()

    # ---- hold mode (walkie-talkie) ----

    def _on_hold_key_press(self, key):
        hold_key = self.cfg.get("push_to_talk_key")
        if hold_key and _key_matches(key, hold_key):
            with self._lock:
                if not self.is_recording:
                    self._start_recording()

    def _on_hold_key_release(self, key):
        hold_key = self.cfg.get("push_to_talk_key")
        if hold_key and _key_matches(key, hold_key):
            with self._lock:
                if self.is_recording:
                    self._stop_and_transcribe()

    def _on_mouse_click(self, x, y, button, pressed):
        if self._mouse_combo is None or button not in self._mouse_combo:
            return

        with self._lock:
            if pressed:
                self._pressed_mouse_buttons.add(button)
            else:
                self._pressed_mouse_buttons.discard(button)

            combo_fully_pressed = self._mouse_combo.issubset(self._pressed_mouse_buttons)

            if combo_fully_pressed and not self.is_recording:
                self._start_recording()
            elif not combo_fully_pressed and self.is_recording:
                self._stop_and_transcribe()

    # ---- shared recording logic ----

    def _start_recording(self):
        self._flush_pending_prefix()
        self._maybe_revert_to_preferred()
        if self._had_previous_session and self.cfg.get("newline_between_sessions", True):
            self._emit([PressKey("enter")])
        self._had_previous_session = True
        self._capitalize_next = True
        # Fresh session, fresh context - don't bias the first chunk with
        # text from a previous, unrelated session.
        self._session_context = ""
        self.is_recording = True
        self.tray.set_listening(True)
        self.recorder.start()
        if self._tk_root is not None:
            self._tk_root.after(0, self._ensure_caption_window)
        log("[VoiceType] Mendengarkan... (bicara, akan diketik bertahap tiap kamu berhenti sejenak)")

    def _ensure_caption_window(self):
        """Opens the Live Caption window if it isn't already open - safe
        to call on every session start, since it's a no-op once it
        exists. This window is never auto-closed: it's a running
        scratchpad (with mic gauge/waveform/stats alongside the caption
        text) the user edits/copies from, torn down only when they close
        it themselves (see on_close below)."""
        if self._caption_window is not None and self._caption_window.winfo_exists():
            self._caption_window.lift()
            return
        self._caption_window = None
        self._caption_text = None

        def on_close():
            self._caption_window = None
            self._caption_text = None

        show_meter = self.cfg.get("show_gain_window", True)
        self._caption_window, self._caption_text = open_live_caption_window(
            self._tk_root,
            on_close=on_close,
            get_level=(lambda: self.recorder.last_rms) if show_meter else None,
            get_threshold=(lambda: self.cfg.get("vad_threshold", 0.002)) if show_meter else None,
            get_stats=stats.get_today_stats,
            get_engine_name=lambda: engine_label(self.cfg.get("engine")),
            get_engine_id=lambda: self.cfg.get("engine"),
            get_processing=lambda: self._processing_status,
            get_live_status=self._get_live_status,
            on_open_settings=self.open_settings,
            on_switch_engine=self.switch_engine,
            list_engines=self._list_engine_choices,
        )

    def _list_engine_choices(self):
        choices = [(name, engine_label(name)) for name in ENGINE_LABEL_KEYS]
        for repo_id in self.cfg.get("custom_models", []):
            name = f"custom:{repo_id}"
            choices.append((name, engine_label(name)))
        return choices

    def _get_live_status(self):
        return {
            "listening": self.is_recording,
            "processing_chunk": self._processing_status is not None,
            "llm_waiting": self._llm_waiting,
            "chunk_progress": self._chunk_progress_text,
        }

    def _emit(self, tokens):
        """Sends `tokens` to whichever output surface(s) are active, per
        the "Output dictation" Settings choice:
        - "direct_typing" (default): real OS keystrokes into whatever app
          has focus, AND mirrored into the Live Caption window if it's
          open.
        - "caption_only": Live Caption window only - no OS keystrokes at
          all, so dictating doesn't touch whatever app currently has
          focus. Copy manually from there when you want it elsewhere.
        - "clipboard": like "caption_only" (no OS keystrokes), but also
          copies the caption window's full text to the clipboard after
          every chunk, so pasting elsewhere always has the latest text
          without having to click the Copy button yourself."""
        mode = self.cfg.get("dictation_output_mode", "direct_typing")
        if mode == "direct_typing":
            execute(tokens)
        if self._caption_text is not None and self._tk_root is not None:
            def _apply_and_mirror(t=tokens, mode=mode):
                apply_caption_tokens(self._caption_text, t)
                if mode == "clipboard":
                    self._copy_caption_to_clipboard()
            self._tk_root.after(0, _apply_and_mirror)

    def _copy_caption_to_clipboard(self):
        if self._caption_text is None or self._tk_root is None:
            return
        try:
            content = self._caption_text.get("1.0", "end-1c")
            self._tk_root.clipboard_clear()
            self._tk_root.clipboard_append(content)
        except tk.TclError:
            pass

    def _maybe_revert_to_preferred(self):
        """If we're currently on a fallback engine (not the user's actual
        preference), try switching back at the start of each new session -
        but not more often than REVERT_COOLDOWN_SECONDS, so a persistently
        broken preferred engine doesn't delay every single session start."""
        if self.cfg.get("engine") == self._preferred_engine:
            return
        now = time.monotonic()
        if now - self._last_revert_attempt < REVERT_COOLDOWN_SECONDS:
            return
        self._last_revert_attempt = now
        threading.Thread(target=self._revert_engine_worker, daemon=True).start()

    def _revert_engine_worker(self):
        preferred = self._preferred_engine
        with self._engine_lock:
            if self.cfg.get("engine") == preferred:
                return
            log(f"[VoiceType] Mencoba kembali ke engine pilihan: {preferred} ...")
            try:
                new_engine = build_engine({**self.cfg, "engine": preferred})
            except Exception as e:
                log(f"[VoiceType] Masih gagal kembali ke {preferred}: {e}")
                return
            self.engine = new_engine
            self.cfg["engine"] = preferred
            self.tray.set_fallback(None)
            log(f"[VoiceType] Berhasil kembali ke engine pilihan: {preferred}")

    def _stop_and_transcribe(self):
        self.is_recording = False
        self.tray.set_listening(False)
        self.recorder.stop()  # flushes any trailing in-progress chunk into the queue
        log("[VoiceType] Berhenti mendengarkan.")

    def _idle_timeout_watchdog(self):
        """Toggle-mode sessions have no "release to stop" like hold/mouse
        mode does, so if the user forgets to toggle off (or walks away),
        a session can keep recording indefinitely. Auto-stop it after a
        configurable stretch of silence."""
        while True:
            time.sleep(2.0)
            timeout = self.cfg.get("idle_timeout_seconds", 60.0)
            if not timeout or timeout <= 0:
                continue
            with self._lock:
                if not self.is_recording or self._active_mode != "toggle":
                    continue
                idle_for = time.monotonic() - self.recorder.last_loud_time
                if idle_for < timeout:
                    continue
                log(f"[VoiceType] Diam {idle_for:.0f}s, menghentikan sesi otomatis.")
                self._stop_and_transcribe()

    def _chunk_consumer_loop(self):
        """Runs for the lifetime of the app: pulls finished audio chunks and
        transcribes+types each one as soon as it's ready, so typing happens
        progressively while a session is still recording the next chunk."""
        while True:
            audio = self.recorder.chunks.get()
            self._process(audio, 16000)

    def _build_context_prompt(self) -> str | None:
        """Combines the Vocabulary list (Settings -> Dikte) with the
        rolling cross-chunk session context into one hint string for
        engine.transcribe()'s context_prompt. Vocabulary goes first and is
        capped short on its own so it still comes through even after
        engines.py's own _truncate_context keeps only the tail of the
        combined string - without that cap, a long session's growing
        context could push the vocabulary hint out of that tail entirely,
        silently losing it right when a long session needs it most."""
        vocabulary = self.cfg.get("vocabulary", [])
        vocab_hint = f"Istilah: {', '.join(vocabulary)}." if vocabulary else ""
        vocab_hint = vocab_hint[:120]
        tail = self._session_context.strip()[-60:] if self._session_context else ""
        return " ".join(p for p in (vocab_hint, tail) if p) or None

    def _process(self, audio, sample_rate):
        duration = len(audio) / sample_rate if len(audio) else 0.0
        rms = float(np.sqrt(np.mean(audio ** 2))) if len(audio) else 0.0

        min_speech_rms = self.cfg.get("min_speech_rms", MIN_SPEECH_RMS)
        if rms < min_speech_rms or duration < MIN_SPEECH_SECONDS:
            log(f"[VoiceType] (dilewati: {duration:.2f}s, rms={rms:.4f} - terlalu pelan/singkat)")
            return

        self._last_chunk_audio = audio.copy()
        self._last_chunk_sample_rate = sample_rate

        self._chunk_seq += 1
        queued = self.recorder.chunks.qsize()
        self._chunk_progress_text = (
            f"Chunk #{self._chunk_seq}" + (f" (antrian: {queued})" if queued else "")
        )

        def _on_attempt(attempt, max_attempts, timeout_seconds):
            self._processing_status = {
                "engine": engine_label(self.cfg.get("engine")),
                "attempt": attempt,
                "max_attempts": max_attempts,
                "timeout_seconds": timeout_seconds,
                "attempt_started": time.monotonic(),
            }

        context_prompt = self._build_context_prompt()

        t0 = time.monotonic()
        try:
            try:
                text = self.engine.transcribe(audio, sample_rate, progress_cb=_on_attempt, context_prompt=context_prompt)
            except Exception as e:
                log(f"[VoiceType] Error transkripsi ({self.cfg.get('engine')}): {e}")
                if not self._fallback_engine_once():
                    return
                try:
                    text = self.engine.transcribe(audio, sample_rate, progress_cb=_on_attempt, context_prompt=context_prompt)
                except Exception as e2:
                    log(f"[VoiceType] Error transkripsi (setelah fallback): {e2}")
                    return
        finally:
            self._processing_status = None
            self._chunk_progress_text = ""
        elapsed = time.monotonic() - t0

        if not text:
            log(f"[VoiceType] (tidak ada suara terdeteksi) [{duration:.2f}s audio, {elapsed:.2f}s transkripsi]")
            return

        normalized = text.strip().lower().strip(".,!?…")
        if normalized in HALLUCINATION_PHRASES and duration < 3.0:
            log(f"[VoiceType] (dibuang, kemungkinan halusinasi: {text!r}) [{duration:.2f}s audio, {elapsed:.2f}s transkripsi]")
            return

        log(f"[VoiceType] Dengar: {text!r}  [{duration:.2f}s audio, {elapsed:.2f}s transkripsi]")
        self._last_chunk_text = text
        if self.cfg.get("log_transcripts", True):
            log_transcript(text, self.cfg.get("engine", "?"), duration, elapsed)

        # Feed this chunk's raw transcript back as context for the *next*
        # chunk (see transcribe()'s context_prompt) - kept as the raw ASR
        # output, not the cleaned-up/paraphrased text below, since it's
        # meant to hint the model about the preceding sentence, not dictate
        # final wording.
        self._session_context = (self._session_context + " " + text).strip()

        if self.cfg.get("remove_stutter_words", True):
            text = remove_stutter(text)

        llm_mode = self.cfg.get("llm_mode", "original")
        if llm_mode in ("paraphrase", "autocorrect"):
            self._llm_waiting = True
            try:
                if llm_mode == "paraphrase":
                    text = llm.paraphrase(text, self.cfg)
                else:
                    text = llm.autocorrect(text, self.cfg)
            except Exception as e:
                log(f"[VoiceType] Gagal {'parafrase' if llm_mode == 'paraphrase' else 'auto-correct'}, pakai teks asli: {e}")
            finally:
                self._llm_waiting = False

        if self._pending_prefix:
            text = f"{self._pending_prefix} {text}"
            self._pending_prefix = ""

        voice_commands = self.cfg.get("voice_commands", {})
        text, dangling_prefix = split_dangling_prefix(text, voice_commands)
        self._pending_prefix = dangling_prefix

        if self.cfg.get("convert_number_words", True):
            text = convert_number_words(text)

        tokens = parse(text, voice_commands)
        tokens, self._capitalize_next = apply_capitalization(tokens, self._capitalize_next)
        self._emit(tokens)
        history.add_entry(
            text, engine=self.cfg.get("engine", "?"), duration=duration, elapsed=elapsed,
            retention_days=self.cfg.get("history_retention_days", history.DEFAULT_RETENTION_DAYS),
        )
        # Only OS keystrokes are undoable - in "caption_only"/"clipboard"
        # mode nothing was typed into any app, so there's nothing for the
        # undo hotkey to remove.
        if self.cfg.get("dictation_output_mode", "direct_typing") == "direct_typing":
            self._last_chunk_char_count = count_typed_chars(tokens)
        else:
            self._last_chunk_char_count = 0
        stats.record("chunks", 1)
        stats.record("chars_typed", self._last_chunk_char_count)
        stats.record("words_typed", len(text.split()))

    def _flush_pending_prefix(self):
        """Called when a session ends: any text that was held back waiting
        for the rest of a multi-word command (and never got it) is just
        normal text after all - type it out."""
        if not self._pending_prefix:
            return
        tokens = [TypeText(self._pending_prefix + " ")]
        self._emit(tokens)
        if self.cfg.get("dictation_output_mode", "direct_typing") == "direct_typing":
            self._last_chunk_char_count = count_typed_chars(tokens)
        self._pending_prefix = ""

    def undo_last_chunk(self):
        count = self._last_chunk_char_count
        if count <= 0:
            log("[VoiceType] Tidak ada chunk terakhir untuk di-undo.")
            return
        self._last_chunk_char_count = 0
        log(f"[VoiceType] Undo chunk terakhir ({count} karakter).")
        undo_chars(count)
        stats.record("undo_count", 1)

    def _fallback_engine_once(self) -> bool:
        """Called right after a transcribe() failure. Switches to the
        configured fallback engine (in-memory only, not saved to
        config.yaml) so the session keeps working instead of dropping
        every chunk. Returns True if a fallback was applied."""
        current = self.cfg.get("engine")
        fallback = ENGINE_FALLBACK.get(current)
        if not fallback:
            return False

        with self._engine_lock:
            # Another thread (or a previous chunk) may have already
            # switched us away from `current` - nothing to do then.
            if self.cfg.get("engine") != current:
                return self.cfg.get("engine") == fallback

            log(f"[VoiceType] Engine {current} gagal, fallback otomatis ke {fallback} ...")
            stats.record("fallback_count", 1)
            self.tray.set_status(f"Fallback ke {fallback}...")
            try:
                new_engine = build_engine({**self.cfg, "engine": fallback})
            except Exception as e:
                log(f"[VoiceType] Fallback ke {fallback} juga gagal: {e}")
                self.tray.set_status("Tidak mendengarkan")
                return False

            self.engine = new_engine
            self.cfg["engine"] = fallback
            log(f"[VoiceType] Engine aktif (fallback): {fallback}")
            self.tray.set_fallback(fallback)
            return True

    def _quit(self):
        self._quitting = True
        if self.is_recording:
            self.recorder.stop()
        # Called from the tray's own thread; os._exit terminates the whole
        # process immediately regardless of which thread calls it (the main
        # thread is parked in the Tk mainloop and won't otherwise notice).
        os._exit(0)

    # ---- engine switching (tray submenu) ----

    def switch_engine(self, name: str):
        # A manual switch is the user stating their preference - stop
        # treating any current fallback as temporary.
        self._preferred_engine = name
        self.tray.set_fallback(None)
        if name == self.cfg.get("engine"):
            return
        threading.Thread(target=self._switch_engine_worker, args=(name,), daemon=True).start()

    def _switch_engine_worker(self, name: str):
        with self._engine_lock:
            self.tray.set_status(f"Memuat engine {name}...")
            log(f"[VoiceType] Mengganti engine ke {name} ...")
            try:
                new_cfg = {**self.cfg, "engine": name}
                new_engine = build_engine(new_cfg)
            except Exception as e:
                log(f"[VoiceType] Gagal memuat engine {name}: {e}")
                self.tray.set_status("Tidak mendengarkan")
                return

            self.engine = new_engine
            self.cfg["engine"] = name
            try:
                update_config_value("engine", name)
            except Exception as e:
                log(f"[VoiceType] Gagal menyimpan pilihan engine ke config.yaml: {e}")

            log(f"[VoiceType] Engine aktif: {name}")
            self.tray.set_status("Tidak mendengarkan" if not self.is_recording else "Mendengarkan")

    # ---- settings window (tray menu) ----
    # Tkinter is not thread-safe: every Tk call must happen on the same
    # thread that runs the Tk mainloop. The tray/hotkey callbacks run on
    # their own threads, so opening the window is scheduled onto the Tk
    # mainloop (running on the main thread, see run()) via root.after().

    def show_stats(self):
        if self._tk_root is None:
            return
        self._tk_root.after(0, self._show_stats_messagebox)

    def _show_stats_messagebox(self):
        from tkinter import messagebox
        messagebox.showinfo("VoiceType - Statistik", stats.get_today_summary())

    def compare_last_chunk(self):
        if self._tk_root is None:
            return
        self._tk_root.after(0, self._compare_last_chunk_worker)

    def _compare_last_chunk_worker(self):
        if self._last_chunk_audio is None:
            from tkinter import messagebox
            messagebox.showinfo("VoiceType - Bandingkan", "Belum ada chunk yang diproses di sesi ini.")
            return
        threading.Thread(target=self._compare_last_chunk_thread, daemon=True).start()

    def _compare_last_chunk_thread(self):
        current = self.cfg.get("engine")
        candidates = ["groq", "openai", "whisper_small", "whisper_medium"]
        other = None
        for name in candidates:
            if name == current:
                continue
            if name == "groq" and not self.cfg.get("groq_api_key"):
                continue
            if name == "openai" and not self.cfg.get("openai_api_key"):
                continue
            other = name
            break

        if other is None:
            text = "Tidak ada engine lain yang siap dipakai untuk dibandingkan (isi API key dulu di Settings)."
        else:
            try:
                compare_engine = build_engine({**self.cfg, "engine": other})
                other_text = compare_engine.transcribe(self._last_chunk_audio, self._last_chunk_sample_rate)
                text = f"Engine saat ini ({current}):\n{self._last_chunk_text}\n\nEngine {other}:\n{other_text}"
            except Exception as e:
                text = f"Gagal transcribe dengan engine {other}: {e}"

        self._tk_root.after(0, lambda: self._show_compare_result(text))

    def _show_compare_result(self, text: str):
        show_text_result(self._tk_root, "VoiceType - Bandingkan chunk terakhir", text)

    def show_about(self):
        if self._tk_root is None:
            return
        self._tk_root.after(0, self._show_about_messagebox)

    def _show_about_messagebox(self):
        from tkinter import messagebox
        messagebox.showinfo("VoiceType - Tentang", get_about_text())

    def show_log(self):
        if self._tk_root is None:
            return
        self._tk_root.after(0, self._build_log_window)

    def _build_log_window(self):
        from voicetype.log_window import open_log_window
        open_log_window(self._tk_root, self.cfg, on_line_count_changed=self._apply_settings_changes)

    def show_history(self):
        if self._tk_root is None:
            return
        self._tk_root.after(0, self._build_history_window)

    def _build_history_window(self):
        from voicetype.history_window import open_history_window
        open_history_window(self._tk_root, self.cfg, on_retention_changed=self._apply_settings_changes)

    def open_settings(self):
        if self._settings_open or self._tk_root is None:
            return
        self._settings_open = True
        self._tk_root.after(0, self._build_settings_window)

    def _build_settings_window(self):
        def clear_flag():
            self._settings_open = False

        try:
            top = open_settings_window(
                self._tk_root, self.cfg, on_saved=self._apply_settings_changes,
                on_show_stats=self.show_stats,
                on_show_about=self.show_about,
                on_compare_last_chunk=self.compare_last_chunk,
                on_show_log=self.show_log,
                on_switch_engine=self.switch_engine,
                on_show_history=self.show_history,
            )
            top.bind("<Destroy>", lambda e: clear_flag() if e.widget is top else None)
        except Exception as e:
            log(f"[VoiceType] Gagal membuka settings: {e}")
            clear_flag()

    def _apply_settings_changes(self, changed: dict):
        log(f"[VoiceType] Settings disimpan: {list(changed.keys())}")
        self.cfg.update(changed)

        if "push_to_talk_mouse_button" in changed:
            self._mouse_combo = self._parse_mouse_combo(changed["push_to_talk_mouse_button"])

        if "chunk_silence_timeout" in changed:
            self.recorder.chunk_silence_timeout = changed["chunk_silence_timeout"]

        if "log_max_lines" in changed or "log_keep_lines" in changed:
            configure_rotation(self.cfg.get("log_max_lines", 30_000), self.cfg.get("log_keep_lines", 10_000))

        if "hotkey" in changed or "undo_hotkey" in changed:
            self._rebind_hotkey()

        if "groq_api_key" in changed or "openai_api_key" in changed or "language" in changed:
            # Rebuild the current engine with the new key/language.
            threading.Thread(
                target=self._switch_engine_worker, args=(self.cfg["engine"],), daemon=True
            ).start()

    def _rebind_hotkey(self, new_hotkey: str = None):
        """Rebuilds the global hotkey listener for both the toggle hotkey
        and the undo hotkey. Pass new_hotkey to change the toggle hotkey;
        omit it to just re-register with whatever's currently in cfg."""
        if new_hotkey:
            self.cfg["hotkey"] = new_hotkey

        if self._hotkey_listener is not None:
            self._hotkey_listener.stop()

        bindings = {self.cfg.get("hotkey", "<ctrl>+<alt>+v"): self.toggle_listening}
        undo_hotkey = self.cfg.get("undo_hotkey")
        if undo_hotkey:
            bindings[undo_hotkey] = self.undo_last_chunk

        self._hotkey_listener = keyboard.GlobalHotKeys(bindings)
        self._hotkey_listener.start()
        log(f"[VoiceType] Hotkey toggle: {self.cfg.get('hotkey')}" + (f" | Undo: {undo_hotkey}" if undo_hotkey else ""))

    def run(self):
        self.tray.run_in_background()

        hotkey_str = self.cfg.get("hotkey", "<ctrl>+<alt>+v")
        hold_key = self.cfg.get("push_to_talk_key")
        hold_button = self.cfg.get("push_to_talk_mouse_button")
        undo_hotkey = self.cfg.get("undo_hotkey")

        log(f"[VoiceType] Siap. Tekan {hotkey_str} untuk toggle mulai/berhenti & ketik.")
        if undo_hotkey:
            log(f"[VoiceType] Tekan {undo_hotkey} untuk undo (hapus) chunk terakhir yang diketik.")
        if hold_key:
            log(f"[VoiceType] Atau TAHAN tombol '{hold_key}' untuk bicara (lepas = selesai).")
        if hold_button:
            log(f"[VoiceType] Atau TAHAN klik '{hold_button}' mouse (semua tombol sekaligus) untuk bicara (lepas salah satu = selesai).")
        self._print_voice_commands()

        threading.Thread(target=self._chunk_consumer_loop, daemon=True).start()
        threading.Thread(target=self._idle_timeout_watchdog, daemon=True).start()

        mouse_listener = mouse.Listener(on_click=self._on_mouse_click)
        mouse_listener.start()

        hold_listener = keyboard.Listener(
            on_press=self._on_hold_key_press,
            on_release=self._on_hold_key_release,
        )
        hold_listener.start()

        self._rebind_hotkey()

        # Tk must live on the main thread. This mainloop() call blocks here
        # for the lifetime of the app (same role threading.Event().wait()
        # played before) while tray/hotkey/hold/consumer threads do the work.
        self._tk_root = tk.Tk()
        self._tk_root.withdraw()
        self._tk_root.mainloop()

    def _print_voice_commands(self):
        commands = self.cfg.get("voice_commands", {})
        if not commands:
            return
        log("[VoiceType] Kata kode suara yang bisa diucapkan:")
        for phrase, action in commands.items():
            print(f"    '{phrase}' -> {action}")


def _key_matches(key, name: str) -> bool:
    """name is a simple key name like 'space', 'f9', or a single character."""
    name = name.strip().lower()
    try:
        char = key.char
    except AttributeError:
        char = None
    if char is not None:
        return char.lower() == name
    key_name = getattr(key, "name", None)
    return key_name == name


def _show_fatal_error(message: str):
    log(f"[VoiceType] FATAL: {message}")
    if sys.platform == "win32" and getattr(sys, "frozen", False):
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, message, "VoiceType - Error", 0x10)


if __name__ == "__main__":
    try:
        config = load_config()
        configure_rotation(config.get("log_max_lines", 30_000), config.get("log_keep_lines", 10_000))
        app = VoiceTypeApp(config)
        app.run()
    except Exception as e:
        _show_fatal_error(str(e))
        sys.exit(1)
