"""Structured logging for Ollama Voice Chat."""
import logging
import sys
from datetime import datetime

LOG_FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"


def setup_logging(level: str = "INFO") -> logging.Logger:
    """Configure and return root logger."""
    log_level = getattr(logging, level.upper(), logging.INFO)
    logging.basicConfig(
        format=LOG_FORMAT,
        level=log_level,
        stream=sys.stdout,
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    return logging.getLogger("ollama_voice_chat")


def get_logger(name: str = "") -> logging.Logger:
    return logging.getLogger(f"ollama_voice_chat.{name}" if name else "ollama_voice_chat")
