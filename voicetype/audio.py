"""Microphone capture with live chunking for a "streaming" feel.

While a session is open (start()..stop()), audio is captured continuously
and automatically cut into short chunks whenever you pause briefly (or a
max chunk length is hit) - each finished chunk is pushed onto `chunks`
immediately so it can be transcribed and typed while you keep talking,
instead of waiting for the whole recording to end.
"""
import queue
import threading
import time
import numpy as np
import sounddevice as sd

SAMPLE_RATE = 16000
BLOCK_SIZE = 1024  # ~64ms blocks at 16kHz


def measure_noise_floor(device=None, duration: float = 1.0) -> float:
    """Records `duration` seconds of ambient (silent) audio and returns a
    robust (median-of-blocks) RMS estimate - used to auto-calibrate
    vad_threshold to the actual mic's gain instead of a one-size-fits-all
    default. Median (not mean/overall RMS) so a single loud transient -
    e.g. the stream-startup "pop" some drivers produce, or a stray click -
    doesn't skew the whole estimate upward."""
    frames = int(SAMPLE_RATE * duration)
    recording = sd.rec(frames, samplerate=SAMPLE_RATE, channels=1, dtype="float32", device=device)
    sd.wait()
    audio = recording[:, 0]

    # Drop the first ~150ms: some drivers emit a loud startup pop there.
    skip = int(SAMPLE_RATE * 0.15)
    audio = audio[skip:] if len(audio) > skip else audio
    if len(audio) < BLOCK_SIZE:
        return 0.0

    block_rms = [
        float(np.sqrt(np.mean(audio[i:i + BLOCK_SIZE] ** 2)))
        for i in range(0, len(audio) - BLOCK_SIZE, BLOCK_SIZE)
    ]
    return float(np.median(block_rms)) if block_rms else 0.0


class LiveRecorder:
    def __init__(
        self,
        device=None,
        vad_threshold: float = 0.012,
        chunk_silence_timeout: float = 0.45,
        chunk_max_seconds: float = 8.0,
    ):
        self.device = device
        self.vad_threshold = vad_threshold
        self.chunk_silence_timeout = chunk_silence_timeout
        self.chunk_max_seconds = chunk_max_seconds

        self.chunks: "queue.Queue[np.ndarray]" = queue.Queue()

        self._mic_queue: "queue.Queue[np.ndarray]" = queue.Queue()
        self._stream = None
        self._capture_thread = None
        self._stop_event = threading.Event()

        # Updated on every ~64ms block while a session is open - read by
        # the floating gain-indicator window to show a live level, not
        # just whenever a finished chunk shows up. A plain float write is
        # fine without a lock: this is just a display value and Python
        # attribute assignment is atomic.
        self.last_rms = 0.0

        # Updated whenever a block is loud enough to count as speech -
        # lets the app auto-stop a toggle-mode session that's been left
        # running with nobody talking (e.g. the user forgot to toggle
        # off).
        self.last_loud_time = time.monotonic()

    def _mic_callback(self, indata, frames, time_info, status):
        self._mic_queue.put(indata[:, 0].copy())

    def start(self):
        self._stop_event.clear()
        self.last_loud_time = time.monotonic()
        with self._mic_queue.mutex:
            self._mic_queue.queue.clear()

        self._stream = sd.InputStream(
            samplerate=SAMPLE_RATE,
            channels=1,
            blocksize=BLOCK_SIZE,
            dtype="float32",
            device=self.device,
            callback=self._mic_callback,
        )
        self._stream.start()

        self._capture_thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._capture_thread.start()

    def stop(self):
        self._stop_event.set()
        if self._capture_thread is not None:
            self._capture_thread.join(timeout=2)
            self._capture_thread = None
        if self._stream is not None:
            self._stream.stop()
            self._stream.close()
            self._stream = None

    def _capture_loop(self):
        blocks = []
        silence_blocks = 0
        started_speaking = False
        silence_blocks_needed = max(1, int(self.chunk_silence_timeout * SAMPLE_RATE / BLOCK_SIZE))
        max_blocks = max(1, int(self.chunk_max_seconds * SAMPLE_RATE / BLOCK_SIZE))

        while not self._stop_event.is_set():
            try:
                block = self._mic_queue.get(timeout=0.1)
            except queue.Empty:
                continue

            volume = float(np.sqrt(np.mean(block ** 2)))
            self.last_rms = volume
            is_loud = volume > self.vad_threshold

            if is_loud:
                started_speaking = True
                silence_blocks = 0
                self.last_loud_time = time.monotonic()
                blocks.append(block)
            elif started_speaking:
                silence_blocks += 1
                blocks.append(block)

            chunk_done = started_speaking and (
                silence_blocks >= silence_blocks_needed or len(blocks) >= max_blocks
            )
            if chunk_done:
                self.chunks.put(np.concatenate(blocks))
                blocks = []
                silence_blocks = 0
                started_speaking = False

        if started_speaking and blocks:
            self.chunks.put(np.concatenate(blocks))
