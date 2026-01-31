"""Configuration for Ollama Voice Chat backend."""
from pathlib import Path
from typing import Optional

# Base paths
BASE_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = BASE_DIR / "models"
SCHEMAS_DIR = BASE_DIR / "schemas"

# Ollama
OLLAMA_MODEL = "llama3.2"
OLLAMA_BASE_URL = "http://localhost:11434"

# Whisper (faster-whisper)
WHISPER_MODEL = "base"
TARGET_SAMPLE_RATE = 16000
# Optional: path to whisper-stt Rust binary for faster STT (build with: cd rust/whisper-stt && cargo build --release)
WHISPER_STT_BIN: Optional[Path] = None  # e.g. Path("rust/whisper-stt/target/release/whisper-stt")

# Piper TTS
PIPER_MODEL_PATH: Optional[Path] = None
PIPER_CONFIG_PATH: Optional[Path] = None

# VAD
SILENCE_DURATION_MS = 1000

# End phrases (configurable)
END_PHRASES = ["バイバイ", "終了", "bye", "goodbye", "stop", "やめる"]

# Memory
MEMORY_MAX_TURNS = 10
MEMORY_SUMMARIZE_THRESHOLD = 5

# TTS chunking
TTS_SENTENCE_END_CHARS = "。！？、. ! ?"
TTS_MAX_CHARS_WITHOUT_PUNCTUATION = 20


def get_piper_paths(lang: str = "ja") -> tuple[Path, Path]:
    """Get Piper model and config paths. Default to Japanese."""
    if PIPER_MODEL_PATH and PIPER_CONFIG_PATH:
        return PIPER_MODEL_PATH, PIPER_CONFIG_PATH
    # Default: models/ja_JP/...
    model_dir = MODELS_DIR / "ja_JP"
    model_path = model_dir / "ja_JP-medium.onnx"
    config_path = model_dir / "ja_JP-medium.onnx.json"
    return model_path, config_path
