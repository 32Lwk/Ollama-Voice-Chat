"""Speech-to-Text service with pluggable backends (faster-whisper or Rust)."""
from typing import Iterator, Optional

from backend.config import TARGET_SAMPLE_RATE
from backend.services.stt_backends import STTBackend, get_stt_backend


class STTService:
    """Stateless STT service. Uses best available backend."""

    def __init__(self, backend: Optional[STTBackend] = None):
        self._backend = backend or get_stt_backend()

    def transcribe(self, audio_bytes: bytes, sample_rate: int = TARGET_SAMPLE_RATE) -> str:
        """Transcribe audio bytes to text."""
        return self._backend.transcribe(audio_bytes, sample_rate)

    def transcribe_stream(
        self, audio_chunks: Iterator[bytes], sample_rate: int = TARGET_SAMPLE_RATE
    ) -> Iterator[str]:
        """Transcribe streaming audio chunks. Yields partial results then final."""
        buffer = b""
        chunk_duration_ms = 500
        samples_per_chunk = sample_rate * chunk_duration_ms // 1000 * 2

        for chunk in audio_chunks:
            buffer += chunk
            if len(buffer) >= samples_per_chunk:
                text = self.transcribe(buffer, sample_rate)
                if text:
                    yield text
                buffer = b""

        if buffer:
            final = self.transcribe(buffer, sample_rate)
            if final:
                yield final
