"""FastAPI application for Ollama Voice Chat."""
import json
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.websocket.handler import VoiceChatHandler

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    # Cleanup if needed


app = FastAPI(title="Ollama Voice Chat", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "ollama-voice-chat"}


@app.get("/api/profiler/stats")
async def profiler_stats():
    from backend.services.profiler import get_stats
    return get_stats()


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    handler = VoiceChatHandler(websocket)
    try:
        while True:
            try:
                message = await websocket.receive()
            except WebSocketDisconnect:
                break

            if "text" in message:
                data = json.loads(message["text"])
                msg_type = data.get("type")
                if msg_type == "interrupt":
                    await handler.handle_interrupt()
                elif msg_type == "audio":
                    await handler.handle_audio_control(data)
            elif "bytes" in message:
                await handler.process_audio(message["bytes"])
    except Exception as e:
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
