"""Startup checks for Ollama Voice Chat."""
import httpx
from pathlib import Path

from backend.config import OLLAMA_BASE_URL, get_piper_paths
from backend.logger import get_logger

log = get_logger("startup")


async def check_ollama() -> tuple[bool, str]:
    """Verify Ollama is running. Returns (ok, message)."""
    try:
        r = httpx.get(f"{OLLAMA_BASE_URL.rstrip('/')}/api/tags", timeout=2.0)
        if r.status_code == 200:
            return True, "OK"
        return False, f"Ollama returned status {r.status_code}"
    except httpx.ConnectError:
        return False, "Ollama が起動していません。`ollama serve` を実行してください。"
    except Exception as e:
        return False, str(e)


def check_piper_models() -> tuple[bool, str]:
    """Verify Piper model files exist. Returns (ok, message)."""
    try:
        model_path, config_path = get_piper_paths()
        if not model_path.exists():
            return False, f"Piper モデルが見つかりません: {model_path}"
        if not config_path.exists():
            return False, f"Piper 設定が見つかりません: {config_path}"
        return True, "OK"
    except Exception as e:
        return False, str(e)


async def run_startup_checks() -> dict:
    """Run all startup checks. Returns status dict."""
    ollama_ok, ollama_msg = await check_ollama()
    piper_ok, piper_msg = check_piper_models()
    status = {
        "ollama": {"ok": ollama_ok, "message": ollama_msg},
        "piper": {"ok": piper_ok, "message": piper_msg},
    }
    if ollama_ok:
        log.info("Ollama: OK")
    else:
        log.warning("Ollama: %s", ollama_msg)
    if piper_ok:
        log.info("Piper: OK")
    else:
        log.warning("Piper: %s", piper_msg)
    return status
