"""LLM service using Ollama with streaming support."""
import json
import re
from datetime import datetime
from typing import AsyncIterator, Optional, Tuple

from backend.config import OLLAMA_BASE_URL, OLLAMA_MODEL

EMOTION_SYSTEM_PROMPT = """
When responding, you may include an emotion tag to guide voice tone.
Format: At the start of your response, you can add [emotion: <label>] where label is one of: neutral, happy, sad, excited, calm, serious, friendly.
If no tag, neutral is assumed. Example: [emotion: friendly] こんにちは！
"""


def build_dynamic_system_prompt(
    current_time: Optional[datetime] = None,
    user_emotion: Optional[str] = None,
) -> str:
    """Build dynamic system prompt with context (time, emotion)."""
    parts = []
    if current_time is None:
        current_time = datetime.now()
    parts.append(f"Current date and time: {current_time.strftime('%Y-%m-%d %H:%M')}.")
    if user_emotion:
        parts.append(f"User appears to be: {user_emotion}. Adapt your tone accordingly.")
    return " ".join(parts)


class LLMService:
    """Stateless LLM service."""

    def __init__(self, model: str = OLLAMA_MODEL, base_url: str = OLLAMA_BASE_URL):
        self.model = model
        self.base_url = base_url

    async def chat_stream(
        self,
        messages: list[dict],
        system_prompt_suffix: str = "",
        user_emotion: Optional[str] = None,
    ) -> AsyncIterator[str]:
        """Stream chat response from Ollama."""
        import ollama

        dynamic = build_dynamic_system_prompt(user_emotion=user_emotion)
        parts = [dynamic]
        if system_prompt_suffix:
            parts.append(system_prompt_suffix)
        parts.append(EMOTION_SYSTEM_PROMPT)
        full_prompt = "\n\n".join(parts)

        client = ollama.AsyncClient(host=self.base_url)
        full_messages = messages.copy()
        if full_prompt:
            first = full_messages[0] if full_messages else {}
            if first.get("role") == "system":
                full_messages[0] = {
                    "role": "system",
                    "content": first["content"] + "\n\n" + full_prompt,
                }
            else:
                full_messages.insert(0, {"role": "system", "content": full_prompt})

        stream = await client.chat(
            model=self.model,
            messages=full_messages,
            stream=True,
        )
        async for chunk in stream:
            content = chunk.get("message", {}).get("content", "")
            if content:
                yield content


def extract_emotion_from_text(text: str) -> Tuple[str, str]:
    """
    Extract [emotion: X] tag from LLM response.
    Returns (cleaned_text, emotion). Emotion defaults to 'neutral'.
    """
    match = re.match(r"^\s*\[emotion:\s*(\w+)\]\s*", text, re.IGNORECASE)
    if match:
        emotion = match.group(1).lower()
        cleaned = text[match.end() :].strip()
        return cleaned, emotion
    return text.strip(), "neutral"


def emotion_to_tts_params(emotion: str) -> dict:
    """Map emotion to Piper TTS parameters (length_scale, etc.)."""
    params = {"length_scale": 1.0, "noise_scale": 0.667}
    if emotion == "excited":
        params["length_scale"] = 0.9
    elif emotion in ("calm", "sad"):
        params["length_scale"] = 1.1
    elif emotion == "happy":
        params["length_scale"] = 0.95
    return params
