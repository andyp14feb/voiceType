"""Transcription engines: local Whisper (small/medium) or Groq cloud Whisper API."""
import io
import time
import wave
import numpy as np


class WhisperLocalEngine:
    """Offline, free, runs on CPU. Uses faster-whisper."""

    def __init__(self, model_size: str = "small", language: str | None = None):
        from faster_whisper import WhisperModel

        self.language = language
        # compute_type "int8" keeps RAM/CPU usage low on a normal PC
        self.model = WhisperModel(model_size, device="cpu", compute_type="int8")

    def transcribe(self, audio: np.ndarray, sample_rate: int) -> str:
        try:
            segments, _ = self.model.transcribe(
                audio,
                language=self.language,
                vad_filter=False,  # we already segment on silence ourselves
                beam_size=1,
                condition_on_previous_text=False,
            )
            return "".join(seg.text for seg in segments).strip()
        except ValueError:
            # Raised by faster-whisper when the clip has no detectable speech at all.
            return ""


class GroqCloudEngine:
    """Free-tier cloud Whisper API from Groq. Needs internet + API key."""

    def __init__(self, api_key: str, language: str | None = None):
        if not api_key:
            raise ValueError("groq_api_key kosong di config.yaml — ambil gratis di https://console.groq.com")
        self.api_key = api_key
        self.language = language

    # A transient failure (connection drop, timeout, 429/5xx) is retried a
    # couple of times with a short backoff before giving up - most of
    # these are a brief network blip, not a reason to fall back to a
    # local engine for the rest of the session.
    MAX_RETRIES = 2
    RETRY_DELAY_SECONDS = 1.0

    def transcribe(self, audio: np.ndarray, sample_rate: int) -> str:
        import requests

        wav_bytes = _float_audio_to_wav_bytes(audio, sample_rate)
        data = {"model": "whisper-large-v3-turbo"}
        if self.language:
            data["language"] = self.language

        last_error = None
        for attempt in range(self.MAX_RETRIES + 1):
            try:
                files = {"file": ("audio.wav", wav_bytes, "audio/wav")}
                resp = requests.post(
                    "https://api.groq.com/openai/v1/audio/transcriptions",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    files=files,
                    data=data,
                    timeout=30,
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
    if engine_name == "groq":
        return GroqCloudEngine(api_key=cfg.get("groq_api_key", ""), language=language)

    raise ValueError(f"Engine tidak dikenal: {engine_name!r}. Pilih whisper_small | whisper_medium | groq")
