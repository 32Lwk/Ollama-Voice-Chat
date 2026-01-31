"""WebSocket handler for voice chat pipeline."""
import asyncio
import json
from asyncio import Task
from typing import Optional

from backend.config import END_PHRASES, TARGET_SAMPLE_RATE
from backend.services.profiler import profile_stt, profile_llm, profile_tts
from backend.services.llm import extract_emotion_from_text, emotion_to_tts_params, LLMService
from backend.services.memory import MemoryManager
from backend.services.stt import STTService
from backend.services.tts import TTSService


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
        self._use_server_vad = data.get("mode") == "vad"

    async def process_audio(self, audio_bytes: bytes):
        """Process audio: STT -> check end -> LLM -> TTS -> stream."""
        try:
            with profile_stt():
                text = self.stt.transcribe(audio_bytes, TARGET_SAMPLE_RATE)
        except Exception as e:
            await self.send_json({"type": "error", "message": str(e)})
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

        response_text = "".join(full_response)
        cleaned_text, emotion = extract_emotion_from_text(response_text)
        if not cleaned_text:
            return

        self.memory.append("assistant", response_text, interrupted=False)

        tts_params = emotion_to_tts_params(emotion)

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
