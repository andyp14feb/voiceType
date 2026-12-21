"""Optional LLM post-processing steps, both sent to the same
OpenAI-compatible chat/completions endpoint (same url/apikey/model as the
"openai_compatible" transcription engine):

- paraphrase(): rewrites the text in a different style (user-configurable
  prompt) - typed instead of the raw transcript.
- autocorrect(): a conservative pass that only fixes likely ASR mistakes
  (cut-off words, mis-heard words, missing punctuation) without changing
  wording, tone, or meaning - meant to clean up the kind of garbled chunk
  boundaries that come from transcribing short audio clips independently.
"""
import requests

AUTOCORRECT_SYSTEM_PROMPT = (
    "Kamu adalah pembetul teks hasil speech-to-text Bahasa Indonesia. "
    "Tugasmu HANYA membetulkan kesalahan yang jelas-jelas berasal dari "
    "kesalahan pengenalan suara: kata yang terpotong di awal/akhir, kata "
    "yang salah dengar (mirip bunyi), atau tanda baca yang hilang. "
    "JANGAN mengubah pilihan kata, gaya bahasa, susunan kalimat, atau "
    "makna - kalau teksnya sudah masuk akal, kembalikan apa adanya. "
    "Jangan menambah kalimat atau komentar apa pun. Balas HANYA dengan "
    "teks hasil koreksi, tanpa tanda kutip atau penjelasan."
)


def _chat_url(transcription_url: str) -> str:
    """Derives the chat/completions URL from the configured
    audio/transcriptions URL (same base path convention OpenAI-compatible
    providers use for both endpoints)."""
    if transcription_url.endswith("/audio/transcriptions"):
        return transcription_url[: -len("/audio/transcriptions")] + "/chat/completions"
    return transcription_url.rstrip("/") + "/chat/completions"


def _chat_complete(system_prompt: str, text: str, cfg: dict) -> str:
    """Returns the chat-completion result, or raises on failure (caller
    decides whether to fall back to the original text)."""
    api_key = cfg.get("openai_compat_api_key", "")
    api_url = cfg.get("openai_compat_url", "")
    model = cfg.get("openai_compat_model", "")

    if not (api_key and api_url and model):
        raise ValueError("OpenAI-compatible url/apikey/model belum diisi di Settings")

    resp = requests.post(
        _chat_url(api_url),
        headers={"Authorization": f"Bearer {api_key}"},
        json={
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": text},
            ],
        },
        timeout=20,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"].strip()


def paraphrase(text: str, cfg: dict) -> str:
    prompt = cfg.get("llm_paraphrase_prompt", "")
    return _chat_complete(prompt, text, cfg)


def autocorrect(text: str, cfg: dict) -> str:
    return _chat_complete(AUTOCORRECT_SYSTEM_PROMPT, text, cfg)
