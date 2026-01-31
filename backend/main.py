"""FastAPI application for Ollama Voice Chat."""
import json
import logging
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from backend.config import (
    CORS_ORIGINS,
    END_PHRASES,
    MAX_AUDIO_BYTES,
    SILENCE_DURATION_MS,
)
from backend.logger import setup_logging, get_logger
from backend.websocket.handler import VoiceChatHandler

FRONTEND_DIR = Path(__file__).resolve().parent.parent

# Global startup status (set in lifespan)
startup_status: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    log = get_logger()
    log.info("Starting Ollama Voice Chat")
    from backend.startup import run_startup_checks
    global startup_status
    startup_status = await run_startup_checks()
    # TTS warmup (load Piper model)
    try:
        from backend.services.tts import TTSService
        tts = TTSService()
        _ = tts.sample_rate
        log.info("TTS warmup: OK")
    except Exception as e:
        log.warning("TTS warmup failed: %s", e)
    yield
    log.info("Shutting down")


app = FastAPI(title="Ollama Voice Chat", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS if isinstance(CORS_ORIGINS, list) else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health():
    """Health check with startup status."""
    return {
        "status": "ok",
        "service": "ollama-voice-chat",
        "checks": startup_status,
    }


@app.get("/api/settings")
async def get_settings():
    """Get current settings (read-only from server)."""
    return {
        "end_phrases": END_PHRASES,
        "silence_duration_ms": SILENCE_DURATION_MS,
        "max_audio_bytes": MAX_AUDIO_BYTES,
    }


@app.get("/api/profiler/stats")
async def profiler_stats():
    """Get profiling statistics."""
    from backend.services.profiler import get_stats
    return get_stats()


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    log = get_logger("ws")
    await websocket.accept()
    log.info("WebSocket connected")
    handler = VoiceChatHandler(websocket)
    try:
        while True:
            try:
                message = await websocket.receive()
            except WebSocketDisconnect:
                log.info("WebSocket disconnected")
                break

            if "text" in message:
                try:
                    data = json.loads(message["text"])
                except json.JSONDecodeError as e:
                    await handler.send_json({"type": "error", "message": f"Invalid JSON: {e}"})
                    continue
                msg_type = data.get("type")
                if msg_type == "interrupt":
                    await handler.handle_interrupt()
                elif msg_type == "audio":
                    await handler.handle_audio_control(data)
            elif "bytes" in message:
                audio_bytes = message["bytes"]
                if len(audio_bytes) > MAX_AUDIO_BYTES:
                    await handler.send_json({
                        "type": "error",
                        "message": f"音声が長すぎます（最大{MAX_AUDIO_BYTES}バイト）",
                    })
                    continue
                await handler.process_audio(audio_bytes)
    except Exception as e:
        log.exception("WebSocket error")
        try:
            await handler.send_json({"type": "error", "message": str(e)})
        except Exception:
            pass
    finally:
        try:
            handler.cancel_current_tasks()
        except Exception:
            pass


if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
