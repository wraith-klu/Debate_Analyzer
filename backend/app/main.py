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


@app.get("/health")
def healthcheck():
    return {
        "status": "online",
        "active_debaters": list(manager.active_debaters.keys()),
        "dashboards_count": len(manager.dashboards),
        "current_speaker": coordinator.current_speaker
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
