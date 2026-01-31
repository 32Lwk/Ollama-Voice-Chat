"""Configuration for Ollama Voice Chat backend. Supports .env override."""
import os
from pathlib import Path
from typing import Optional

# Try to load .env
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Base paths
BASE_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = Path(os.getenv("MODELS_DIR", str(BASE_DIR / "models")))
SCHEMAS_DIR = BASE_DIR / "schemas"

# Ollama
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

# Whisper (faster-whisper)
WHISPER_MODEL = os.getenv("WHISPER_MODEL", "base")
TARGET_SAMPLE_RATE = int(os.getenv("TARGET_SAMPLE_RATE", "16000"))
WHISPER_STT_BIN: Optional[Path] = None
_bin = os.getenv("WHISPER_STT_BIN")
if _bin:
    WHISPER_STT_BIN = Path(_bin)

# Piper TTS
PIPER_MODEL_PATH: Optional[Path] = None
PIPER_CONFIG_PATH: Optional[Path] = None
_piper_model = os.getenv("PIPER_MODEL_PATH")
_piper_config = os.getenv("PIPER_CONFIG_PATH")
if _piper_model:
    PIPER_MODEL_PATH = Path(_piper_model)
if _piper_config:
    PIPER_CONFIG_PATH = Path(_piper_config)

# VAD
SILENCE_DURATION_MS = int(os.getenv("SILENCE_DURATION_MS", "1000"))

# End phrases (comma-separated in env)
_end_phrases = os.getenv("END_PHRASES", "バイバイ,終了,bye,goodbye,stop,やめる")
END_PHRASES = [p.strip() for p in _end_phrases.split(",") if p.strip()] or ["バイバイ", "終了", "bye", "goodbye", "stop", "やめる"]

# Memory
MEMORY_MAX_TURNS = int(os.getenv("MEMORY_MAX_TURNS", "10"))
MEMORY_SUMMARIZE_THRESHOLD = int(os.getenv("MEMORY_SUMMARIZE_THRESHOLD", "5"))

# Audio limits (30 seconds at 16kHz mono int16)
MAX_AUDIO_BYTES = int(os.getenv("MAX_AUDIO_BYTES", str(16000 * 30 * 2)))

# CORS
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*")
if CORS_ORIGINS != "*":
    CORS_ORIGINS = [o.strip() for o in CORS_ORIGINS.split(",") if o.strip()]

# TTS chunking
TTS_SENTENCE_END_CHARS = "。！？、. ! ?"
TTS_MAX_CHARS_WITHOUT_PUNCTUATION = 20


def get_piper_paths(lang: str = "ja") -> tuple[Path, Path]:
    """Get Piper model and config paths. Default to Japanese."""
    if PIPER_MODEL_PATH and PIPER_CONFIG_PATH:
        return PIPER_MODEL_PATH, PIPER_CONFIG_PATH
    model_dir = MODELS_DIR / "ja_JP"
    model_path = model_dir / "ja_JP-medium.onnx"
    config_path = model_dir / "ja_JP-medium.onnx.json"
    return model_path, config_path
