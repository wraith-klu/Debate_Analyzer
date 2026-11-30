"""
FastAPI application entrypoint for Near-Real-Time Debate Analyzer.
Provides:
- WebSocket /ws/audio/{speaker_id} for debater mic streaming
- WebSocket /ws/dashboard for real-time frontend updates
- REST APIs for debate state, manual turn switching, and mock debate playback
"""
import logging
import asyncio
from pathlib import Path
from typing import Dict, List, Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.app.schemas.debate import DebateSetupRequest
from backend.app.services.debate_coordinator import coordinator

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("debate-analyzer.api")

app = FastAPI(
    title="Debate Analyzer API",
    description="Near-real-time dual-speaker live debate analysis engine",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ConnectionManager:
    def __init__(self):
        self.active_debaters: Dict[str, WebSocket] = {}
        self.dashboards: List[WebSocket] = []

    async def connect_debater(self, websocket: WebSocket, speaker_id: str):
        await websocket.accept()
        self.active_debaters[speaker_id] = websocket
        logger.info(f"Debater connected: {speaker_id}")
        await self.broadcast({
            "type": "debater_status",
            "speaker_id": speaker_id,
            "status": "connected"
        })

    def disconnect_debater(self, speaker_id: str):
        if speaker_id in self.active_debaters:
            del self.active_debaters[speaker_id]
            logger.info(f"Debater disconnected: {speaker_id}")

    async def connect_dashboard(self, websocket: WebSocket):
        await websocket.accept()
        self.dashboards.append(websocket)
        logger.info(f"Dashboard connected. Total active dashboards: {len(self.dashboards)}")
        # Immediately sync current debate state to new dashboard
        await websocket.send_json({
            "type": "debate_state_sync",
            "payload": coordinator.get_state()
        })

    def disconnect_dashboard(self, websocket: WebSocket):
        if websocket in self.dashboards:
            self.dashboards.remove(websocket)
            logger.info(f"Dashboard disconnected. Remaining: {len(self.dashboards)}")

    async def broadcast(self, message: dict):
        dead_connections = []
        for ws in self.dashboards:
            try:
                await ws.send_json(message)
            except Exception:
                dead_connections.append(ws)
        for dead_ws in dead_connections:
            self.disconnect_dashboard(dead_ws)


manager = ConnectionManager()
# Link coordinator's event dispatcher directly to the dashboard broadcaster
coordinator.set_broadcast_callback(manager.broadcast)


@app.api_route("/", methods=["GET", "HEAD"])
def root():
    return {
        "status": "running",
        "service": "Debate Analyzer AI Backend",
        "message": "Backend is running successfully!",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health")
def healthcheck():
    return {
        "status": "online",
        "active_debaters": list(manager.active_debaters.keys()),
        "dashboards_count": len(manager.dashboards),
        "current_speaker": coordinator.current_speaker
    }


@app.get("/api/hardware/status")
def hardware_status():
    """
    Read-only diagnostic endpoint reporting host CPU, RAM, disk, optional GPU,
    and loaded AI service readiness without affecting active debate state.
    """
    import os
    import platform
    import shutil

    # CPU info
    cpu_cores = os.cpu_count() or 1
    cpu_percent = None
    ram_total_gb = None
    ram_available_gb = None

    try:
        import psutil
        cpu_percent = psutil.cpu_percent(interval=0.05)
        vm = psutil.virtual_memory()
        ram_total_gb = round(vm.total / (1024 ** 3), 2)
        ram_available_gb = round(vm.available / (1024 ** 3), 2)
    except Exception:
        # Windows stdlib fallback for RAM
        if platform.system() == "Windows":
            try:
                import ctypes

                class MEMORYSTATUSEX(ctypes.Structure):
                    _fields_ = [
                        ("dwLength", ctypes.c_ulong),
                        ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong),
                        ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong),
                        ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong),
                        ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                    ]

                stat = MEMORYSTATUSEX()
                stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
                ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
                ram_total_gb = round(stat.ullTotalPhys / (1024 ** 3), 2)
                ram_available_gb = round(stat.ullAvailPhys / (1024 ** 3), 2)
            except Exception:
                pass

    # Disk space on workspace drive
    disk = shutil.disk_usage(str(Path(__file__).resolve().parent))
    disk_free_gb = round(disk.free / (1024 ** 3), 2)
    disk_total_gb = round(disk.total / (1024 ** 3), 2)

    # Optional CUDA GPU check
    gpu_available = False
    gpu_name = None
    try:
        import torch
        if torch.cuda.is_available():
            gpu_available = True
            gpu_name = torch.cuda.get_device_name(0)
    except Exception:
        pass

    # Loaded AI services check (read-only)
    from backend.app.services.audio_service import transcription_service
    from backend.app.services.argument_service import argument_service
    from backend.app.services.fallacy_service import fallacy_service
    from backend.app.services.nli_service import nli_service
    from backend.app.services.sentence_llm_service import sentence_llm_service

    return {
        "host": {
            "os": f"{platform.system()} {platform.release()}",
            "processor": platform.processor() or platform.machine(),
            "cpu_cores": cpu_cores,
            "cpu_percent": cpu_percent,
            "ram_total_gb": ram_total_gb,
            "ram_available_gb": ram_available_gb,
            "disk_free_gb": disk_free_gb,
            "disk_total_gb": disk_total_gb,
            "gpu_available": gpu_available,
            "gpu_name": gpu_name,
        },
        "engines": {
            "whisper_asr": transcription_service.model is not None,
            "argument_onnx": getattr(argument_service, "engine", None) is not None,
            "fallacy_onnx": getattr(fallacy_service, "engine", None) is not None,
            "nli_linker": getattr(nli_service, "model", None) is not None,
            "gemini_api_configured": sentence_llm_service.client is not None,
        },
    }


@app.get("/api/debate/state")
def get_debate_state():
    """Returns full snapshot of active debate session."""
    return coordinator.get_state()


@app.post("/api/debate/setup")
async def setup_debate_session(setup_data: DebateSetupRequest):
    """Sets the debate topic and team profiles in text format before debate commences."""
    state = await coordinator.setup_debate(
        topic=setup_data.topic,
        team_a_name=setup_data.team_a_name,
        team_a_speaker=setup_data.team_a_speaker,
        team_b_name=setup_data.team_b_name,
        team_b_speaker=setup_data.team_b_speaker
    )
    return {"status": "debate_configured", "state": state}


@app.post("/api/debate/turn/end")
async def end_speaker_turn(speaker_id: Optional[str] = None):
    """Manually triggers end-of-turn scoring and speaker transition."""
    summary = await coordinator.end_turn(speaker_id)
    return {"status": "turn_ended", "summary": summary}


@app.post("/api/debate/analyze")
async def analyze_full_debate():
    """Runs sentence-by-sentence LLM fact-check & comparative text analysis across both teams' claims."""
    result = await coordinator.run_full_analysis()
    return {"status": "analysis_complete", **result}


@app.post("/api/debate/reset")
def reset_debate():
    """Resets all debate scores, claim graphs, and buffers."""
    coordinator.reset_debate()
    return {"status": "debate_reset"}


@app.post("/api/debate/mock/stream")
async def trigger_mock_stream():
    """Triggers background mock debate simulation for live presentation demo."""
    from backend.app.services.mock_streamer import run_mock_debate_simulation
    asyncio.create_task(run_mock_debate_simulation(delay_factor=0.6))
    return {"status": "simulation_started"}


@app.websocket("/ws/audio/{speaker_id}")
async def debater_audio_websocket(
    websocket: WebSocket,
    speaker_id: str,
    room_id: str = Query(default="main-room")
):
    """
    Receives raw 16kHz PCM audio stream from debater's microphone.
    Routes bytes to streaming VAD & faster-whisper buffer.
    """
    await manager.connect_debater(websocket, speaker_id)
    try:
        while True:
            chunk = await websocket.receive_bytes()
            await coordinator.ingest_audio_chunk(speaker_id, chunk)
    except WebSocketDisconnect:
        manager.disconnect_debater(speaker_id)
        await manager.broadcast({
            "type": "debater_status",
            "speaker_id": speaker_id,
            "status": "disconnected"
        })


@app.websocket("/ws/dashboard")
async def dashboard_websocket(websocket: WebSocket):
    """
    WebSocket endpoint for spectator React dashboards.
    Receives real-time streaming updates: sentences, claims, fallacies, attacks, and rubrics.
    """
    await manager.connect_dashboard(websocket)
    try:
        while True:
            data = await websocket.receive_json()
            # Dashboard control actions (e.g. buzzer, reset)
            action = data.get("action")
            if action == "end_turn":
                await coordinator.end_turn(data.get("speaker_id"))
            elif action == "submit_transcript":
                text = (data.get("text") or "").strip()
                speaker_id = data.get("speaker_id") or coordinator.current_speaker
                if text:
                    await coordinator.process_sentence(speaker_id, text, 0.0, 0.0)
            elif action == "reset":
                coordinator.reset_debate()
                await manager.broadcast({"type": "debate_state_sync", "payload": coordinator.get_state()})
    except WebSocketDisconnect:
        manager.disconnect_dashboard(websocket)


# Mount frontend production build directory
FRONTEND_DIST_DIR = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent / "frontend"

if FRONTEND_DIST_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIST_DIR), html=True), name="frontend-dist")
elif FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app.main:app", host="0.0.0.0", port=8000, reload=True)
