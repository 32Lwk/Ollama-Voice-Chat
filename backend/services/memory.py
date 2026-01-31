"""Conversation memory with sliding window and summarization."""
from typing import Optional

from backend.config import MEMORY_MAX_TURNS, MEMORY_SUMMARIZE_THRESHOLD


class MemoryManager:
    """
    Manages conversation history with:
    - Sliding window: keep last N turns
    - Summarization: compress older turns into a single message when threshold exceeded
    """

    def __init__(
        self,
        max_turns: int = MEMORY_MAX_TURNS,
        summarize_threshold: int = MEMORY_SUMMARIZE_THRESHOLD,
    ):
        self.max_turns = max_turns
        self.summarize_threshold = summarize_threshold
        self._messages: list[dict] = []
        self._summarized_prefix: Optional[str] = None

    def append(self, role: str, content: str, interrupted: bool = False) -> None:
        """Add a message. If interrupted, content may be partial."""
        self._messages.append({
            "role": role,
            "content": content,
            "interrupted": interrupted,
        })

    def get_messages(self) -> list[dict]:
        """Get messages formatted for Ollama API (role, content only)."""
        msgs = []
        if self._summarized_prefix:
            msgs.append({"role": "system", "content": f"Previous conversation summary:\n{self._summarized_prefix}"})
        for m in self._messages:
            content = m["content"]
            if m.get("interrupted"):
                content = f"[Interrupted] {content}"
            msgs.append({"role": m["role"], "content": content})
        return msgs

    def _needs_summarization(self) -> bool:
        return len(self._messages) > self.max_turns + self.summarize_threshold

    async def summarize_if_needed(self, llm_service) -> None:
        """Summarize oldest messages if over threshold."""
        if not self._needs_summarization():
            return
        to_summarize = self._messages[: self.summarize_threshold]
        self._messages = self._messages[self.summarize_threshold :]
        text = "\n".join(
            f"{m['role']}: {m['content']}" for m in to_summarize
        )
        prompt = f"Summarize this conversation concisely in 2-3 sentences:\n\n{text}"
        full_summary = []
        async for chunk in llm_service.chat_stream([{"role": "user", "content": prompt}]):
            full_summary.append(chunk)
        summary = "".join(full_summary).strip()
        if summary:
            self._summarized_prefix = (self._summarized_prefix or "") + "\n" + summary
        elif self._summarized_prefix:
            pass
        else:
            self._summarized_prefix = f"[Previous conversation]: {text[:500]}..."

    def clear(self) -> None:
        """Reset memory."""
        self._messages = []
        self._summarized_prefix = None
