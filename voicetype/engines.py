"""Transcription engines: local Whisper (small/medium) or Groq cloud Whisper API."""
import io
import time
import wave
import numpy as np


class WhisperLocalEngine:
    """Offline, free. Uses faster-whisper - on CPU (int8, low RAM/CPU
    usage) by default, or on an NVIDIA GPU (float16, needs CUDA +
    cuDNN) when device="cuda"."""

    def __init__(self, model_size: str = "small", language: str | None = None, device: str = "cpu", compute_type: str = "int8"):
        from faster_whisper import WhisperModel

        self.language = language
        try:
            self.model = WhisperModel(model_size, device=device, compute_type=compute_type)
        except Exception as e:
            if device == "cuda":
                raise RuntimeError(
                    f"Gagal memuat model {model_size!r} di GPU (CUDA): {e}. "
                    "Pastikan driver NVIDIA + CUDA/cuDNN terpasang, atau pakai engine offline CPU "
                    "(Whisper Small/Medium) sebagai gantinya."
                ) from e
            raise

    def transcribe(self, audio: np.ndarray, sample_rate: int, progress_cb=None, context_prompt: str | None = None) -> str:
        if progress_cb:
            # Local/offline - no network round trip or timeout to report.
            progress_cb(1, 1, None)
        try:
            segments, _ = self.model.transcribe(
                audio,
                language=self.language,
                vad_filter=False,  # we already segment on silence ourselves
                beam_size=1,
                # condition_on_previous_text stays False - that flag feeds
                # the model's own last output back in and tends to spiral
                # into repeated/hallucinated text over a long session.
                # initial_prompt is the safer way to give cross-chunk
                # context: a hint, not something the model must continue.
                condition_on_previous_text=False,
                initial_prompt=_truncate_context(context_prompt),
            )
            return "".join(seg.text for seg in segments).strip()
        except ValueError:
            # Raised by faster-whisper when the clip has no detectable speech at all.
            return ""


class _OpenAICompatibleEngine:
    """Base for any cloud transcription API that mirrors OpenAI's
    /audio/transcriptions endpoint shape (Groq and OpenAI itself both
    do) - only the URL, model name, and API key differ between them."""

    # A transient failure (connection drop, timeout, 429/5xx) is retried a
    # couple of times with a short backoff before giving up - most of
    # these are a brief network blip, not a reason to fall back to a
    # local engine for the rest of the session.
    MAX_RETRIES = 2
    RETRY_DELAY_SECONDS = 1.0

    # Dynamic timeout: a longer chunk genuinely needs more upload+inference
    # time, so a flat timeout either times out short chunks' occasional
    # slow responses too eagerly, or makes long chunks wait way past what
    # a real failure would need. timeout = BASE + audio_seconds * PER_SECOND,
    # clamped to [MIN, MAX].
    REQUEST_TIMEOUT_BASE_SECONDS = 8.0
    REQUEST_TIMEOUT_PER_AUDIO_SECOND = 2.0
    REQUEST_TIMEOUT_MIN_SECONDS = 12.0
    REQUEST_TIMEOUT_MAX_SECONDS = 45.0

    def __init__(self, api_key: str, api_url: str, model: str, language: str | None, provider_label: str, key_hint: str):
        if not api_key:
            raise ValueError(f"{provider_label} API key kosong di config.yaml — {key_hint}")
        self.api_key = api_key
        self.api_url = api_url
        self.model = model
        self.language = language

    def _request_timeout_for(self, audio_seconds: float) -> float:
        timeout = self.REQUEST_TIMEOUT_BASE_SECONDS + audio_seconds * self.REQUEST_TIMEOUT_PER_AUDIO_SECOND
        return min(self.REQUEST_TIMEOUT_MAX_SECONDS, max(self.REQUEST_TIMEOUT_MIN_SECONDS, timeout))

    def transcribe(self, audio: np.ndarray, sample_rate: int, progress_cb=None, context_prompt: str | None = None) -> str:
        import requests

        audio_seconds = len(audio) / sample_rate if len(audio) else 0.0
        request_timeout = self._request_timeout_for(audio_seconds)

        wav_bytes = _float_audio_to_wav_bytes(audio, sample_rate)
        data = {"model": self.model}
        if self.language:
            data["language"] = self.language
        context_prompt = _truncate_context(context_prompt)
        if context_prompt:
            # The /audio/transcriptions "prompt" field biases vocabulary
            # and carries style/context across requests - it's a hint, not
            # something the model must continue verbatim, so it's safe to
            # reuse across independently-sent chunks.
            data["prompt"] = context_prompt

        last_error = None
        for attempt in range(self.MAX_RETRIES + 1):
            if progress_cb:
                progress_cb(attempt + 1, self.MAX_RETRIES + 1, request_timeout)
            try:
                files = {"file": ("audio.wav", wav_bytes, "audio/wav")}
                resp = requests.post(
                    self.api_url,
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    files=files,
                    data=data,
                    timeout=request_timeout,
                )
                resp.raise_for_status()
                return resp.json().get("text", "").strip()
            except (requests.ConnectionError, requests.Timeout) as e:
                last_error = e
            except requests.HTTPError as e:
                if e.response is not None and e.response.status_code in (401, 403):
                    raise  # not transient - propagate immediately, no retry
                last_error = e

            if attempt < self.MAX_RETRIES:
                time.sleep(self.RETRY_DELAY_SECONDS)

        raise last_error


class GroqCloudEngine(_OpenAICompatibleEngine):
    """Free-tier cloud Whisper API from Groq. Needs internet + API key."""

    def __init__(self, api_key: str, language: str | None = None):
        super().__init__(
            api_key,
            api_url="https://api.groq.com/openai/v1/audio/transcriptions",
            model="whisper-large-v3-turbo",
            language=language,
            provider_label="Groq",
            key_hint="ambil gratis di https://console.groq.com",
        )


class OpenAIWhisperEngine(_OpenAICompatibleEngine):
    """OpenAI's own Whisper API. Needs internet + API key (paid, no free tier)."""

    def __init__(self, api_key: str, model: str = "whisper-1", language: str | None = None):
        super().__init__(
            api_key,
            api_url="https://api.openai.com/v1/audio/transcriptions",
            model=model or "whisper-1",
            language=language,
            provider_label="OpenAI",
            key_hint="buat di https://platform.openai.com/api-keys",
        )


class OpenAICompatibleEngine(_OpenAICompatibleEngine):
    """Any self-hosted or third-party API that mirrors OpenAI's
    /audio/transcriptions endpoint shape, with user-supplied URL/key/model
    (e.g. a local whisper.cpp server, Azure OpenAI, OpenRouter, etc.)."""

    def __init__(self, api_key: str, api_url: str, model: str, language: str | None = None):
        super().__init__(
            api_key,
            api_url=api_url,
            model=model,
            language=language,
            provider_label="OpenAI-compatible",
            key_hint="isi url/apikey/model di Settings",
        )


def _truncate_context(context_prompt: str | None) -> str | None:
    """Whisper's prompt/initial_prompt is meant as a short hint (it only
    influences the start of decoding, and both APIs cap it around ~200
    tokens) - passing the whole session's growing transcript would waste
    most of it and risk the API truncating mid-word. Keep just the tail,
    roughly the last sentence or two."""
    if not context_prompt:
        return None
    return context_prompt.strip()[-200:] or None


def _float_audio_to_wav_bytes(audio: np.ndarray, sample_rate: int) -> bytes:
    pcm16 = (np.clip(audio, -1.0, 1.0) * 32767).astype(np.int16)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm16.tobytes())
    return buf.getvalue()


def build_engine(cfg: dict):
    engine_name = cfg.get("engine", "whisper_small")
    language = cfg.get("language")

    if engine_name == "whisper_small":
        return WhisperLocalEngine(model_size="small", language=language)
    if engine_name == "whisper_medium":
        return WhisperLocalEngine(model_size="medium", language=language)
    if engine_name == "whisper_large_gpu":
        return WhisperLocalEngine(
            model_size="large-v3-turbo", language=language, device="cuda",
            compute_type=cfg.get("whisper_gpu_compute_type", "float16"),
        )
    if engine_name == "whisper_large_v3_cpu":
        return WhisperLocalEngine(model_size="Systran/faster-whisper-large-v3", language=language)
    if engine_name == "whisper_distil_large_v3":
        return WhisperLocalEngine(model_size="Systran/faster-distil-whisper-large-v3", language=language)
    if engine_name.startswith("custom:"):
        # A user-added HF repo id of a CTranslate2-converted Whisper model
        # (Settings -> Manajemen Model -> "Tambah model custom") - same
        # WhisperLocalEngine, just with the repo id typed in instead of
        # picked from the built-in list.
        return WhisperLocalEngine(model_size=engine_name[len("custom:"):], language=language)
    if engine_name == "groq":
        return GroqCloudEngine(api_key=cfg.get("groq_api_key", ""), language=language)
    if engine_name == "openai":
        return OpenAIWhisperEngine(
            api_key=cfg.get("openai_api_key", ""),
            model=cfg.get("openai_model", "whisper-1"),
            language=language,
        )
    if engine_name == "openai_compatible":
        return OpenAICompatibleEngine(
            api_key=cfg.get("openai_compat_api_key", ""),
            api_url=cfg.get("openai_compat_url", ""),
            model=cfg.get("openai_compat_model", ""),
            language=language,
        )

    raise ValueError(
        f"Engine tidak dikenal: {engine_name!r}. Pilih whisper_small | whisper_medium | "
        "whisper_large_gpu | whisper_large_v3_cpu | whisper_distil_large_v3 | "
        "groq | openai | openai_compatible"
    )
