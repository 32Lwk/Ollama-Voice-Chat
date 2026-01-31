"""Text-to-Speech service using Piper with streaming."""
import re
from pathlib import Path
from typing import Iterator, Optional

from backend.config import (
    TTS_MAX_CHARS_WITHOUT_PUNCTUATION,
    TTS_SENTENCE_END_CHARS,
    get_piper_paths,
)


def split_text_for_tts(text: str) -> list[str]:
    """
    Split text into chunks for TTS with context-aware sentence boundaries.
    - Avoid splitting on punctuation inside (...), 「...」, [...], etc.
    - Only split on sentence-ending chars when NOT inside brackets.
    """
    if not text.strip():
        return []

    opens = "([「『\"'"
    closes = ")]」』\"'"
    sentence_ends = set(TTS_SENTENCE_END_CHARS)
    chunks = []
    current = []
    depth = 0
    i = 0

    while i < len(text):
        c = text[i]
        if c in opens:
            depth += 1
            current.append(c)
        elif c in closes and depth > 0:
            depth -= 1
            current.append(c)
        elif c in sentence_ends and depth == 0:
            current.append(c)
            chunk = "".join(current).strip()
            if chunk:
                chunks.append(chunk)
            current = []
        else:
            current.append(c)
        i += 1

    if current:
        chunk = "".join(current).strip()
        if chunk:
            chunks.append(chunk)

    result = []
    for chunk in chunks:
        if len(chunk) > TTS_MAX_CHARS_WITHOUT_PUNCTUATION and not any(
            c in chunk for c in TTS_SENTENCE_END_CHARS
        ):
            for j in range(0, len(chunk), TTS_MAX_CHARS_WITHOUT_PUNCTUATION):
                sub = chunk[j : j + TTS_MAX_CHARS_WITHOUT_PUNCTUATION]
                if sub.strip():
                    result.append(sub.strip())
        else:
            result.append(chunk)

    return result


class TTSService:
    """TTS service with streaming output."""

    def __init__(self, model_path: Optional[Path] = None, config_path: Optional[Path] = None):
        if model_path is None or config_path is None:
            model_path, config_path = get_piper_paths()
        self.model_path = Path(model_path)
        self.config_path = Path(config_path)
        self._voice = None

    def _get_voice(self):
        if self._voice is None:
            try:
                from piper.voice import PiperVoice
            except ImportError:
                from piper import PiperVoice
            self._voice = PiperVoice.load(str(self.model_path), str(self.config_path))
        return self._voice

    @property
    def sample_rate(self) -> int:
        return self._get_voice().config.sample_rate

    def synthesize_stream(
        self,
        text: str,
        length_scale: float = 1.0,
        noise_scale: float = 0.667,
    ) -> Iterator[bytes]:
        """Stream TTS audio chunks for given text."""
        voice = self._get_voice()
        chunks = split_text_for_tts(text)
        for chunk in chunks:
            if not chunk:
                continue
            if hasattr(voice, "synthesize_stream_raw"):
                for audio_bytes in voice.synthesize_stream_raw(chunk):
                    yield audio_bytes
            elif hasattr(voice, "synthesize"):
                result = voice.synthesize(chunk)
                if result:
                    # synthesize may return bytes or list of bytes
                    if isinstance(result, bytes):
                        yield result
                    else:
                        for b in result:
                            if b:
                                yield b
