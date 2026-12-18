"""Optional LLM paraphrasing step: sends the transcribed text to an
OpenAI-compatible chat/completions endpoint (same url/apikey/model as the
"openai_compatible" transcription engine) and types back the paraphrase
instead of the raw transcript."""
import requests


def _chat_url(transcription_url: str) -> str:
    """Derives the chat/completions URL from the configured
    audio/transcriptions URL (same base path convention OpenAI-compatible
    providers use for both endpoints)."""
    if transcription_url.endswith("/audio/transcriptions"):
        return transcription_url[: -len("/audio/transcriptions")] + "/chat/completions"
    return transcription_url.rstrip("/") + "/chat/completions"


def paraphrase(text: str, cfg: dict) -> str:
    """Returns the paraphrased text, or raises on failure (caller decides
    whether to fall back to the original text)."""
    api_key = cfg.get("openai_compat_api_key", "")
    api_url = cfg.get("openai_compat_url", "")
    model = cfg.get("openai_compat_model", "")
    prompt = cfg.get("llm_paraphrase_prompt", "")

    if not (api_key and api_url and model):
        raise ValueError("OpenAI-compatible url/apikey/model belum diisi di Settings")

    resp = requests.post(
        _chat_url(api_url),
        headers={"Authorization": f"Bearer {api_key}"},
        json={
            "model": model,
            "messages": [
                {"role": "system", "content": prompt},
                {"role": "user", "content": text},
            ],
        },
        timeout=20,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"].strip()
