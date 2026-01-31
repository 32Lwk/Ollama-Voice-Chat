"""STT backend abstraction. Supports Python (faster-whisper) and optional Rust binary."""
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional

from backend.config import TARGET_SAMPLE_RATE, WHISPER_MODEL, WHISPER_STT_BIN


class STTBackend(ABC):
    @abstractmethod
    def transcribe(self, audio_bytes: bytes, sample_rate: int = TARGET_SAMPLE_RATE) -> str:
        pass


class FasterWhisperBackend(STTBackend):
    def __init__(self, model_size: str = WHISPER_MODEL):
        self.model_size = model_size
        self._model = None

    def _get_model(self):
        if self._model is None:
            from faster_whisper import WhisperModel
            self._model = WhisperModel(self.model_size, device="cpu", compute_type="int8")
        return self._model

    def transcribe(self, audio_bytes: bytes, sample_rate: int = TARGET_SAMPLE_RATE) -> str:
        import numpy as np
        model = self._get_model()
        audio = np.frombuffer(audio_bytes, dtype=np.int16)
        audio_float = audio.astype(np.float32) / 32768.0
        segments, _ = model.transcribe(audio_float, language=None, beam_size=1)
        return " ".join(s.text.strip() for s in segments if s.text.strip())


class WhisperSttBinaryBackend(STTBackend):
    """Uses whisper-stt Rust binary if available (faster, lower latency)."""
    def __init__(self, bin_path: Optional[Path] = None):
        self.bin_path = bin_path or self._find_binary()

    def _find_binary(self) -> Optional[Path]:
        if WHISPER_STT_BIN and WHISPER_STT_BIN.exists():
            return WHISPER_STT_BIN
        base = Path(__file__).resolve().parent.parent.parent
        candidates = [
            base / "rust" / "whisper-stt" / "target" / "release" / "whisper-stt",
            base / "rust" / "whisper-stt" / "target" / "debug" / "whisper-stt",
        ]
        for p in candidates:
            if p.exists():
                return p
        return None

    def transcribe(self, audio_bytes: bytes, sample_rate: int = TARGET_SAMPLE_RATE) -> str:
        import subprocess
        if not self.bin_path:
            raise RuntimeError("whisper-stt binary not found. Build with: cd rust/whisper-stt && cargo build --release")
        result = subprocess.run(
            [str(self.bin_path)],
            input=audio_bytes,
            capture_output=True,
            timeout=30,
        )
        if result.returncode != 0:
            raise RuntimeError(f"whisper-stt failed: {result.stderr.decode()}")
        return result.stdout.decode().strip()


def get_stt_backend() -> STTBackend:
    """Return best available STT backend."""
    rust = WhisperSttBinaryBackend()
    if rust.bin_path:
        return rust
    return FasterWhisperBackend()
