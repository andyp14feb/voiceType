"""Microphone capture: manual start/stop recording (push-to-talk style).

Recording never auto-cuts on silence — it only ends when you explicitly stop
it (e.g. by pressing the hotkey again), so long pauses while thinking never
truncate what you're saying.
"""
import numpy as np
import sounddevice as sd

SAMPLE_RATE = 16000
BLOCK_SIZE = 1024  # ~64ms blocks at 16kHz


class Recorder:
    def __init__(self, device=None):
        self.device = device
        self._buffer: list[np.ndarray] = []
        self._stream = None

    def _callback(self, indata, frames, time_info, status):
        self._buffer.append(indata[:, 0].copy())

    def start(self):
        self._buffer = []
        self._stream = sd.InputStream(
            samplerate=SAMPLE_RATE,
            channels=1,
            blocksize=BLOCK_SIZE,
            dtype="float32",
            device=self.device,
            callback=self._callback,
        )
        self._stream.start()

    def stop(self):
        """Stops recording and returns (audio, sample_rate), or None if nothing was captured."""
        if self._stream is None:
            return None
        self._stream.stop()
        self._stream.close()
        self._stream = None

        if not self._buffer:
            return None
        audio = np.concatenate(self._buffer)
        self._buffer = []
        return audio, SAMPLE_RATE
