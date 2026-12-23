"""Catalog of local Whisper models manageable from Settings -> Manajemen
Model: see which are already downloaded, how much disk they use, fetch one
ahead of time instead of waiting for it mid-dictation, or delete one you no
longer use.

These all reuse faster-whisper/huggingface_hub's own cache (the same cache
WhisperLocalEngine already downloads into on first use) - this module just
adds visibility and manual control over that cache, it doesn't introduce a
separate download mechanism. Cloud engines (groq/openai/openai_compatible)
need no download, so they aren't listed here.

NVIDIA Parakeet and the other non-Whisper models Hex (github.com/anomalyco/
hex) offers are NOT in this catalog yet: they need a different runtime
(NeMo's RNNT/TDT decoder, not a CTranslate2 Whisper decoder) that faster-
whisper can't just load like another repo id - wiring one up for real,
tested accuracy is separate follow-up work, not something to fake here."""
import threading

# repo_id is passed straight to faster-whisper's WhisperModel(repo_id, ...) -
# it already understands both the short names ("small", "medium", ...) and a
# full HF repo id of a CTranslate2-converted Whisper model.
MODELS = [
    {
        "id": "small",
        "repo_id": "small",
        "cache_repo_id": "Systran/faster-whisper-small",
        "engine": "whisper_small",
        "label_key": "model_small",
        "approx_size_mb": 480,
    },
    {
        "id": "medium",
        "repo_id": "medium",
        "cache_repo_id": "Systran/faster-whisper-medium",
        "engine": "whisper_medium",
        "label_key": "model_medium",
        "approx_size_mb": 1500,
    },
    {
        "id": "large-v3-turbo",
        "repo_id": "large-v3-turbo",
        "cache_repo_id": "Systran/faster-whisper-large-v3-turbo",
        "engine": "whisper_large_gpu",
        "label_key": "model_large_v3_turbo",
        "approx_size_mb": 1600,
    },
    {
        "id": "large-v3",
        "repo_id": "Systran/faster-whisper-large-v3",
        "cache_repo_id": "Systran/faster-whisper-large-v3",
        "engine": "whisper_large_v3_cpu",
        "label_key": "model_large_v3",
        "approx_size_mb": 3100,
    },
    {
        "id": "distil-large-v3",
        "repo_id": "Systran/faster-distil-whisper-large-v3",
        "cache_repo_id": "Systran/faster-distil-whisper-large-v3",
        "engine": "whisper_distil_large_v3",
        "label_key": "model_distil_large_v3",
        "approx_size_mb": 1500,
    },
]


def custom_entries(cfg: dict) -> list:
    """Builds the same shape of dict as MODELS' entries for each HF repo id
    the user has added by hand (Settings -> Manajemen Model -> "Tambah
    model custom"), so the model table/engine switch can treat them
    identically to the built-in recommendations."""
    entries = []
    for repo_id in cfg.get("custom_models", []):
        entries.append({
            "id": repo_id,
            "repo_id": repo_id,
            "cache_repo_id": repo_id,
            "engine": f"custom:{repo_id}",
            "label_key": None,
            "label_text": repo_id,
            "approx_size_mb": None,
            "is_custom": True,
        })
    return entries


def model_status(cache_repo_id: str) -> dict:
    """{"downloaded": bool, "size_mb": float|None} - reads the local
    huggingface_hub cache index, no network call."""
    try:
        from huggingface_hub import scan_cache_dir
        cache_info = scan_cache_dir()
    except Exception:
        return {"downloaded": False, "size_mb": None}
    for repo in cache_info.repos:
        if repo.repo_id == cache_repo_id:
            return {"downloaded": True, "size_mb": repo.size_on_disk / (1024 * 1024)}
    return {"downloaded": False, "size_mb": None}


def download_model_async(repo_id: str, on_done, on_error):
    """Downloads (or verifies, if already cached) a model in a background
    thread - loading WhisperModel is the simplest way to trigger
    faster-whisper's own download-into-cache logic, the exact same path
    it already takes the first time that model is actually used for
    transcription. on_done()/on_error(exc) are called from that thread,
    NOT the Tk main thread - callers touching Tk widgets must marshal back
    via root.after(0, ...)."""
    def _worker():
        try:
            from faster_whisper import WhisperModel
            WhisperModel(repo_id, device="cpu", compute_type="int8")
            on_done()
        except Exception as e:
            on_error(e)
    threading.Thread(target=_worker, daemon=True).start()


def delete_model(cache_repo_id: str) -> None:
    from huggingface_hub import scan_cache_dir
    cache_info = scan_cache_dir()
    for repo in cache_info.repos:
        if repo.repo_id == cache_repo_id:
            revisions = [rev.commit_hash for rev in repo.revisions]
            cache_info.delete_revisions(*revisions).execute()
            return
