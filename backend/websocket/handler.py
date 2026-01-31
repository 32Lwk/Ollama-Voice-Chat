"""WebSocket handler for voice chat pipeline."""
import asyncio
import json
from asyncio import Task
from concurrent.futures import ThreadPoolExecutor
from typing import Optional

from backend.config import END_PHRASES, TARGET_SAMPLE_RATE
from backend.logger import get_logger
from backend.services.profiler import profile_stt, profile_llm, profile_tts
from backend.services.llm import extract_emotion_from_text, emotion_to_tts_params, LLMService
from backend.services.memory import MemoryManager
from backend.services.stt import STTService
from backend.services.tts import TTSService


log = get_logger("handler")
_executor = ThreadPoolExecutor(max_workers=2)


def _user_facing_error(e: Exception) -> str:
    """Convert internal errors to user-friendly messages."""
    msg = str(e).lower()
    if "connection" in msg or "connect" in msg or "refused" in msg:
        return "Ollama が起動していません。`ollama serve` を実行してください。"
    if "not found" in msg or "404" in msg:
        return "Ollama モデルが見つかりません。`ollama pull <model>` でモデルを取得してください。"
    return str(e)


def is_end_phrase(text: str) -> bool:
    """Check if user said an end phrase."""
    t = text.strip().lower()
    return any(phrase.lower() in t or t == phrase.lower() for phrase in END_PHRASES)


class VoiceChatHandler:
    def __init__(self, websocket):
        self.ws = websocket
        self.stt = STTService()
        self.llm = LLMService()
        self.tts = TTSService()
        self.memory = MemoryManager()
        self._tts_task: Optional[Task] = None
        self._llm_task: Optional[Task] = None
        self._interrupted = False
        self._use_server_vad = False

    async def send_json(self, obj: dict):
        await self.ws.send_text(json.dumps(obj))

    async def send_binary(self, data: bytes):
        await self.ws.send_bytes(data)

    def cancel_current_tasks(self):
        """Cancel any running LLM/TTS tasks (e.g. on disconnect or interrupt)."""
        self._interrupted = True
        if self._tts_task and not self._tts_task.done():
            self._tts_task.cancel()
        if self._llm_task and not self._llm_task.done():
            self._llm_task.cancel()

    async def handle_interrupt(self):
        self.cancel_current_tasks()
        await self.send_json({"type": "interrupt_ack"})

    async def handle_audio_control(self, data: dict):
        mode = data.get("mode", "vad")
        self._use_server_vad = mode == "server_vad"

    async def process_audio(self, audio_bytes: bytes):
        """Process audio: optional VAD extraction -> STT -> check end -> LLM -> TTS -> stream."""
        to_transcribe = audio_bytes
        if self._use_server_vad and len(audio_bytes) > 16000:  # > 1 sec at 16kHz
            try:
                from backend.services.vad import VADService
                vad = VADService()
                segments = vad.get_speech_segments(audio_bytes, TARGET_SAMPLE_RATE)
                if segments:
                    to_transcribe = b"".join(segments)
            except Exception as e:
                log.warning("Server VAD failed, using full audio: %s", e)

        loop = asyncio.get_event_loop()
        try:
            with profile_stt():
                text = await loop.run_in_executor(
                    _executor,
                    lambda: self.stt.transcribe(to_transcribe, TARGET_SAMPLE_RATE),
                )
        except Exception as e:
            log.exception("STT failed")
            await self.send_json({"type": "error", "message": _user_facing_error(e)})
            return

        if not text.strip():
            return

        await self.send_json({"type": "stt_final", "text": text})

        if is_end_phrase(text):
            await self.send_json({"type": "session_end"})
            self.memory.clear()
            return

        self.memory.append("user", text, interrupted=False)
        await self.send_json({"type": "thinking"})

        self._interrupted = False
        full_response = []

        async def run_llm():
            messages = self.memory.get_messages()
            with profile_llm() as record_first:
                async for chunk in self.llm.chat_stream(messages):
                    if self._interrupted:
                        return
                    record_first()
                    full_response.append(chunk)
                    await self.send_json({"type": "llm_chunk", "text": chunk})

        self._llm_task = asyncio.create_task(run_llm())
        try:
            await self._llm_task
        except asyncio.CancelledError:
            partial = "".join(full_response)
            if partial:
                self.memory.append("assistant", partial, interrupted=True)
            return
        except Exception as e:
            log.exception("LLM failed")
            await self.send_json({"type": "error", "message": _user_facing_error(e)})
            return

        response_text = "".join(full_response)
        cleaned_text, emotion = extract_emotion_from_text(response_text)
        if not cleaned_text:
            return

        self.memory.append("assistant", response_text, interrupted=False)

        tts_params = emotion_to_tts_params(emotion)
        await self.send_json({"type": "tts_config", "sample_rate": self.tts.sample_rate})

        async def run_tts():
            with profile_tts(0) as add_chunk:
                for chunk in self.tts.synthesize_stream(cleaned_text, **tts_params):
                    if self._interrupted:
                        return
                    add_chunk()
                    await self.send_binary(chunk)

        self._tts_task = asyncio.create_task(run_tts())
        try:
            await self._tts_task
        except asyncio.CancelledError:
            pass

        await self.memory.summarize_if_needed(self.llm)
