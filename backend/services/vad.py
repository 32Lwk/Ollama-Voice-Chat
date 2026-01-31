"""Voice Activity Detection using Silero VAD (server-side fallback)."""
from typing import Iterator, List

import numpy as np


class VADService:
    """Server-side VAD for fallback when frontend VAD is unavailable."""

    def __init__(self, threshold: float = 0.5):
        self.threshold = threshold
        self._model = None
        self._get_speech_timestamps = None

    def _get_model(self):
        if self._model is None:
            import torch
            model, utils = torch.hub.load(
                "snakers4/silero-vad",
                model="silero_vad",
                force_reload=False,
                onnx=False,
                trust_repo=True,
            )
            self._model = model
            self._get_speech_timestamps = utils[0]
        return self._model

    def is_speech(self, audio_chunk: bytes, sample_rate: int = 16000) -> bool:
        """Return True if audio chunk contains speech."""
        import torch
        model = self._get_model()
        audio = np.frombuffer(audio_chunk, dtype=np.int16)
        audio_float = audio.astype(np.float32) / 32768.0
        tensor = torch.tensor(audio_float)
        prob = model(tensor, sample_rate).item()
        return prob >= self.threshold

    def get_speech_segments(
        self,
        audio_buffer: bytes,
        sample_rate: int = 16000,
    ) -> List[bytes]:
        """
        Extract speech segments from full audio buffer.
        Returns list of byte segments, one per detected speech region.
        """
        import torch
        model = self._get_model()
        get_speech_timestamps = self._get_speech_timestamps

        audio = np.frombuffer(audio_buffer, dtype=np.int16)
        audio_float = audio.astype(np.float32) / 32768.0
        tensor = torch.tensor(audio_float)

        timestamps = get_speech_timestamps(tensor, model, sampling_rate=sample_rate)
        if not timestamps:
            return []

        segments = []
        for ts in timestamps:
            start = ts["start"]
            end = ts["end"]
            segment = audio[start:end].tobytes()
            segments.append(segment)
        return segments
