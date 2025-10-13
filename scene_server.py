#!/usr/bin/env python3
"""
Scene Server - Director-First Architecture
Coordinates scene orchestration with proper character loading and caching
Supports concurrent multi-user sessions
"""

import asyncio
import logging
import json
import uuid
import time
from typing import Dict, Any, Optional, List
from enum import Enum

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Cookie, Response
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import uvicorn
from contextlib import asynccontextmanager
import websockets

# Import the enhanced orchestrator and agents
from turn_manager import TurnManager
from tts_service import generate_tts

# Configure logging - simple format for readability
logging.basicConfig(
    level=logging.INFO,
    format='%(message)s'  # Just the message, no metadata noise
)
logger = logging.getLogger(__name__)

# Import secrets for API keys
import os
try:
    from .scene_manager_secrets import CLAUDE_API_KEY, LAURA_API_KEY, DIRECTOR_API_KEY
    logger.info(f"✅ Loaded API keys from scene_manager_secrets.py")
except ImportError:
    try:
        # Try direct import if running as script
        import scene_manager_secrets
        CLAUDE_API_KEY = scene_manager_secrets.CLAUDE_API_KEY
        LAURA_API_KEY = scene_manager_secrets.LAURA_API_KEY
        DIRECTOR_API_KEY = scene_manager_secrets.DIRECTOR_API_KEY
        logger.info(f"✅ Loaded API keys from scene_manager_secrets.py")
    except ImportError:
        # Fallback to environment variables (HuggingFace Secrets)
        CLAUDE_API_KEY = os.environ.get("CLAUDE_API_KEY")
        LAURA_API_KEY = os.environ.get("LAURA_API_KEY")
        DIRECTOR_API_KEY = os.environ.get("DIRECTOR_API_KEY") or os.environ.get("ANTHROPIC_API_KEY")
        if CLAUDE_API_KEY and LAURA_API_KEY:
            logger.info(f"✅ Loaded API keys from environment variables")
        else:
            logger.warning("⚠️  Missing API keys in environment - scene start will fail")

class SceneState(Enum):
    IDLE = "idle"
    ACTIVE = "active"
    STOPPING = "stopping"

# Session management constants
MAX_CONCURRENT_SESSIONS = 3  # Conservative limit based on API rate limits
SESSION_TIMEOUT_SECONDS = 3600  # 1 hour of inactivity

class SceneManager:
    """Main scene management server - per-session instance"""

    def __init__(self, session_id: str):
        self.session_id = session_id
        self.orchestrator = None  # Type will be TurnManager when loaded
        self.state = SceneState.IDLE
        self.current_scene_id: Optional[str] = None
        self.loaded_agents = {}
        self.original_topic: Optional[str] = None  # Store original topic for comparison
        self.last_activity = time.time()  # Track activity for cleanup

    async def start_scene(self, scene_params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Start a new scene with director guidance and character context

        Args:
            scene_params: Scene configuration from iOS

        Returns:
            Status dict
        """
        self.last_activity = time.time()

        if self.state != SceneState.IDLE:
            raise HTTPException(status_code=400, detail="A scene is already active in this session")

        logger.info(f"🎭 Starting enhanced scene with topic: {scene_params.get('topic')}")

        try:
            # Get API keys from params or use defaults from secrets
            claude_api_key = scene_params.get("claude_api_key") or CLAUDE_API_KEY
            laura_api_key = scene_params.get("laura_api_key") or LAURA_API_KEY
            director_api_key = scene_params.get("director_api_key") or DIRECTOR_API_KEY

            # Validate minimum requirements
            if not claude_api_key or not laura_api_key:
                logger.error("Missing required API keys for agents")
                raise ValueError("Claude and Laura API keys are required")

            if not director_api_key:
                logger.error("🚨 Missing DIRECTOR_API_KEY - scene cannot start without Director")
                raise ValueError("Director API key is required for scene orchestration")

            # Get scene parameters
            topic = scene_params.get("topic", "a friendly debate")
            self.original_topic = topic  # Store original for comparison on continue
            participants = scene_params.get("participants") or ["claude", "laura"]  # Handle None case
            intensity = scene_params.get("intensity", "medium")
            max_turns = scene_params.get("max_turns", 6)

            # Agent services are already running (started by app.py)
            # Just configure URLs to connect to them
            agent_service_urls = {}
            if "claude" in participants:
                agent_service_urls["claude"] = "http://localhost:8001"
                logger.info("Using Claude agent service at http://localhost:8001")
            if "laura" in participants:
                agent_service_urls["laura"] = "http://localhost:8002"
                logger.info("Using Laura agent service at http://localhost:8002")

            logger.info(f"Agent services configured: {list(agent_service_urls.keys())}")

            # Create turn manager with Director-first architecture
            self.orchestrator = TurnManager(
                director_api_key=director_api_key,  # Director is the brain
                agent_service_urls=agent_service_urls,  # URLs to agent services
                max_turns=max_turns,
                session_id=self.session_id  # Pass session ID for dialogue distribution
            )

            self.state = SceneState.ACTIVE
            self.current_scene_id = f"scene_{int(asyncio.get_event_loop().time())}"

            # Start orchestration with director guidance
            asyncio.create_task(
                self.orchestrator.run_scene(
                    topic=topic,
                    participants=participants,
                    intensity=intensity
                )
            )

            logger.info(f"✅ Scene started: {self.current_scene_id}")

            return {
                "status": "success",
                "scene_id": self.current_scene_id,
                "message": f"Scene started with {len(participants)} participants",
                "topic": topic,
                "intensity": intensity,
                "participants": participants,
                "has_director": director_api_key is not None
            }

        except Exception as e:
            logger.error(f"Failed to start scene: {e}", exc_info=True)
            self.state = SceneState.IDLE
            raise HTTPException(status_code=500, detail=str(e))

    async def stop_scene(self) -> Dict[str, Any]:
        """Stop the current scene"""
        if self.state != SceneState.ACTIVE:
            return {"status": "no_scene", "message": "No active scene to stop"}

        logger.info(f"🛑 Stopping scene: {self.current_scene_id}")
        self.state = SceneState.STOPPING

        try:
            if self.orchestrator:
                await self.orchestrator.stop()

            # Agent services remain running (managed by app.py)
            # Just clear the orchestrator reference
            self.loaded_agents = {}

            self.state = SceneState.IDLE
            stopped_id = self.current_scene_id
            self.current_scene_id = None

            return {
                "status": "stopped",
                "scene_id": stopped_id,
                "message": "Scene stopped successfully"
            }

        except Exception as e:
            logger.error(f"Error stopping scene: {e}")
            self.state = SceneState.IDLE
            return {"status": "error", "message": str(e)}

    async def continue_scene(self, additional_turns: int = 6, current_topic: Optional[str] = None) -> Dict[str, Any]:
        """
        Continue a finished scene with additional turns
        Works with TurnManager's event-driven architecture

        Args:
            additional_turns: Number of additional turns to add
            current_topic: Current topic from UI (for comparison with original)

        Returns:
            Status dict
        """
        self.last_activity = time.time()

        try:
            # Check if we have a scene to continue
            if not self.orchestrator:
                return {
                    "status": "error",
                    "message": "No scene to continue. Please start a new scene."
                }

            # Get current state
            last_completed = self.orchestrator.last_completed_turn
            last_distributed = self.orchestrator.last_distributed_turn
            old_max = self.orchestrator.max_turns

            # Check if scene is truly finished (reached max_turns)
            # Don't just check scene_active - it might be in transition
            if last_completed < old_max:
                return {
                    "status": "error",
                    "message": f"Scene is still running. Completed {last_completed}/{old_max} turns. Wait for it to finish."
                }

            logger.info(f"🔄 Continuing scene from turn {last_completed} with {additional_turns} more turns")
            logger.info(f"📊 Current state: completed={last_completed}, distributed={last_distributed}, max={old_max}")

            # Check for topic change (if current_topic provided and different from original)
            director_guidance = None
            if current_topic and current_topic.strip():  # Not blank
                if self.original_topic and current_topic != self.original_topic:
                    logger.info(f"🔄 Topic change detected in continue_scene")
                    # Call orchestrator to handle topic change with Director
                    director_guidance = await self.orchestrator._handle_topic_change(current_topic)
                    self.original_topic = current_topic  # Update stored original
                else:
                    logger.info(f"📝 Topic unchanged or same as original, continuing mechanically")
            else:
                logger.info(f"📝 No topic provided or blank, treating as unchanged")

            # Extend max_turns
            self.orchestrator.max_turns = old_max + additional_turns
            logger.info(f"📈 Extended max_turns from {old_max} to {self.orchestrator.max_turns}")

            # Reactivate the scene
            self.orchestrator.scene_active = True
            self.orchestrator.stop_event.clear()
            self.state = SceneState.ACTIVE

            # Trigger continuation by generating and distributing the next turn
            next_turn = last_completed + 1

            # Generate next turn if not already generated (MUST AWAIT)
            if next_turn not in self.orchestrator.exchanges:
                logger.info(f"🎬 Generating turn {next_turn} to continue scene")

                # If we have Director guidance, we need to inject it into the next turn generation
                # We'll temporarily store it and the turn generation will pick it up
                if director_guidance:
                    # Store guidance for next turn (will be picked up in _generate_turn)
                    self.orchestrator._pending_director_guidance = director_guidance

                await self.orchestrator._generate_turn(next_turn)
                logger.info(f"✅ Turn {next_turn} generated")

            # Now distribute it via handle_playback_complete
            # This will also restart the N+2 buffering cascade
            logger.info(f"🔄 Distributing turn {next_turn} and restarting cascade")
            await self.orchestrator.handle_playback_complete(last_completed)

            return {
                "status": "continued",
                "message": f"Scene continued with {additional_turns} additional turns",
                "last_completed_turn": last_completed,
                "next_turn": next_turn,
                "new_max_turns": self.orchestrator.max_turns,
                "director_involved": director_guidance is not None
            }

        except Exception as e:
            logger.error(f"Error continuing scene: {e}")
            return {"status": "error", "message": str(e)}

    def get_status(self) -> Dict[str, Any]:
        """Get current scene status"""
        base_status = {
            "state": self.state.value,
            "scene_id": self.current_scene_id,
            "loaded_agents": list(self.loaded_agents.keys())
        }

        if self.state == SceneState.ACTIVE and self.orchestrator:
            orchestrator_status = self.orchestrator.get_status()
            combined_status = {**base_status, **orchestrator_status}

            # Override state to "finished" if scene is complete
            if (orchestrator_status.get("turns_completed", 0) >= orchestrator_status.get("max_turns", float('inf'))
                and not orchestrator_status.get("active", True)):
                combined_status["state"] = "finished"

            return combined_status

        return base_status

# Session management infrastructure
scene_managers: Dict[str, SceneManager] = {}  # session_id -> SceneManager
session_lock = asyncio.Lock()  # Protect concurrent access to scene_managers

def generate_session_id() -> str:
    """Generate a unique session ID"""
    return str(uuid.uuid4())

async def get_or_create_session(session_id: Optional[str] = None) -> tuple[str, SceneManager]:
    """
    Get existing session or create new one

    Args:
        session_id: Existing session ID or None for new session

    Returns:
        Tuple of (session_id, SceneManager)
    """
    async with session_lock:
        # Clean up expired sessions first
        await cleanup_expired_sessions()

        # If no session_id provided, create new session
        if not session_id or session_id not in scene_managers:
            # Check session limit
            if len(scene_managers) >= MAX_CONCURRENT_SESSIONS:
                raise HTTPException(
                    status_code=503,
                    detail=f"Server at capacity ({MAX_CONCURRENT_SESSIONS} concurrent sessions). Please try again later."
                )

            # Create new session
            new_session_id = generate_session_id()
            scene_managers[new_session_id] = SceneManager(new_session_id)
            logger.info(f"📝 Created new session: {new_session_id} ({len(scene_managers)}/{MAX_CONCURRENT_SESSIONS})")
            return new_session_id, scene_managers[new_session_id]

        # Return existing session
        manager = scene_managers[session_id]
        manager.last_activity = time.time()
        return session_id, manager

async def cleanup_expired_sessions():
    """Remove sessions that have been inactive for too long"""
    current_time = time.time()
    expired = []

    for session_id, manager in list(scene_managers.items()):
        if current_time - manager.last_activity > SESSION_TIMEOUT_SECONDS:
            expired.append(session_id)

    for session_id in expired:
        logger.info(f"🗑️ Cleaning up expired session: {session_id}")
        manager = scene_managers[session_id]
        if manager.state == SceneState.ACTIVE:
            await manager.stop_scene()
        del scene_managers[session_id]

    if expired:
        logger.info(f"♻️ Cleaned up {len(expired)} expired sessions ({len(scene_managers)} remaining)")

async def remove_session(session_id: str):
    """Explicitly remove a session"""
    async with session_lock:
        if session_id in scene_managers:
            manager = scene_managers[session_id]
            if manager.state == SceneState.ACTIVE:
                await manager.stop_scene()
            del scene_managers[session_id]
            logger.info(f"🗑️ Removed session: {session_id} ({len(scene_managers)} remaining)")

# FastAPI app with lifespan management
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🎭 Scene Server starting (multi-session mode)...")
    yield
    logger.info("🎭 Scene Server shutting down...")
    # Stop all active sessions
    for session_id, manager in list(scene_managers.items()):
        if manager.state != SceneState.IDLE:
            await manager.stop_scene()

app = FastAPI(title="Scene Server", version="3.0.0", lifespan=lifespan)

# Mount static files for web interface (use absolute paths for Docker)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")
app.mount("/agents", StaticFiles(directory=os.path.join(BASE_DIR, "agents")), name="agents")

# Mount /tmp/audio for TTS files (HuggingFace has read-only /app filesystem)
import os
tmp_audio_dir = "/tmp/audio"
os.makedirs(tmp_audio_dir, exist_ok=True)
app.mount("/tmp/audio", StaticFiles(directory=tmp_audio_dir), name="audio")

# Request models
class StartSceneRequest(BaseModel):
    topic: str = "general conversation"
    participants: Optional[List[str]] = None
    intensity: str = "medium"  # low/medium/high
    max_turns: int = 6  # Default scene length
    claude_api_key: Optional[str] = None
    laura_api_key: Optional[str] = None
    director_api_key: Optional[str] = None

class DialoguePayload(BaseModel):
    """Dialogue distribution request from turn_manager"""
    speaker: str
    turn: int
    text: str
    is_first: bool  # True for turn 1, False for all others
    mood: str = None
    speaking_image: str = None
    idle_image: str = None
    tool: Dict = None  # Laura's tool data

# API Endpoints
@app.get("/")
async def root():
    """Serve the web interface"""
    static_path = os.path.join(os.path.dirname(__file__), "static", "index.html")
    return FileResponse(static_path)

@app.post("/scene/start")
async def start_scene_endpoint(
    request: StartSceneRequest,
    response: Response,
    session_id: Optional[str] = Cookie(default=None)
):
    """Start a new enhanced scene with director and character context"""
    # Get or create session
    new_session_id, manager = await get_or_create_session(session_id)

    # Set session cookie for client
    response.set_cookie(key="session_id", value=new_session_id, httponly=True, max_age=SESSION_TIMEOUT_SECONDS)

    result = await manager.start_scene(request.model_dump())
    result["session_id"] = new_session_id
    return result

@app.post("/scene/stop")
async def stop_scene_endpoint(session_id: Optional[str] = Cookie(default=None)):
    """Stop the current scene"""
    if not session_id or session_id not in scene_managers:
        raise HTTPException(status_code=404, detail="No active session found")

    manager = scene_managers[session_id]
    return await manager.stop_scene()

@app.post("/scene/continue")
async def continue_scene_endpoint(request: dict, session_id: Optional[str] = Cookie(default=None)):
    """Continue a stopped scene with additional turns"""
    if not session_id or session_id not in scene_managers:
        raise HTTPException(status_code=404, detail="No active session found")

    manager = scene_managers[session_id]
    additional_turns = request.get("additional_turns", 6)
    current_topic = request.get("current_topic")  # Optional: current topic from UI
    return await manager.continue_scene(additional_turns, current_topic)

@app.get("/scene/status")
async def get_status_endpoint(session_id: Optional[str] = Cookie(default=None)):
    """Get current scene status"""
    if not session_id or session_id not in scene_managers:
        return {
            "state": "no_session",
            "message": "No active session found",
            "active_sessions": len(scene_managers),
            "max_sessions": MAX_CONCURRENT_SESSIONS
        }

    manager = scene_managers[session_id]
    status = manager.get_status()
    status["session_id"] = session_id
    status["active_sessions"] = len(scene_managers)
    status["max_sessions"] = MAX_CONCURRENT_SESSIONS
    return status

# Webhook for playback events
@app.post("/playback_complete")
async def playback_complete_webhook(request: dict, session_id: Optional[str] = Cookie(default=None)):
    """
    Webhook for playback completion events from gameboy devices
    Drives the N+2 generation pattern
    """
    try:
        completed_turn = request.get("turn")
        from_device = request.get("from_device")

        logger.info(f"📨 Playback complete: turn {completed_turn} from {from_device} (session: {session_id})")

        if not session_id or session_id not in scene_managers:
            logger.warning(f"Playback complete for unknown session: {session_id}")
            return {"status": "ignored", "reason": "Unknown session"}

        manager = scene_managers[session_id]

        if manager.state == SceneState.ACTIVE and completed_turn is not None:
            if manager.orchestrator:
                # Forward to orchestrator for N+2 generation (NON-BLOCKING)
                asyncio.create_task(manager.orchestrator.handle_playback_complete(completed_turn))
                return {"status": "acknowledged", "turn": completed_turn}

        logger.debug(f"Ignoring playback_complete: state={manager.state.value}, turn={completed_turn}")
        return {"status": "ignored", "reason": "No active scene or invalid turn"}

    except Exception as e:
        logger.error(f"Error handling playback_complete: {e}")
        return {"status": "error", "message": str(e)}

@app.post("/playback_started")
async def playback_started_webhook(request: dict):
    """Optional webhook for tracking when playback starts"""
    try:
        turn = request.get("turn")
        from_device = request.get("from_device")
        logger.info(f"🎵 Playback started: turn {turn} from {from_device}")
        return {"status": "acknowledged"}
    except Exception as e:
        logger.error(f"Error handling playback_started: {e}")
        return {"status": "error", "message": str(e)}

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    # Check if any sessions are active
    any_active = any(m.state == SceneState.ACTIVE for m in scene_managers.values())

    return {
        "status": "healthy",
        "service": "Scene Server v3.0",
        "mode": "director-guided with character caching",
        "scene_active": any_active,
        "active_sessions": len(scene_managers),
        "features": {
            "director": DIRECTOR_API_KEY is not None,
            "caching": True,
            "character_context": True
        }
    }


@app.get("/api/tts")
async def get_tts_audio(text: str, speaker: str):
    """Generate or retrieve cached TTS audio using ElevenLabs"""
    import os
    api_key = os.getenv("ELEVENLABS_API_KEY")
    logger.info(f"🔊 TTS request for {speaker}: '{text[:50]}...' (API key present: {bool(api_key)})")

    try:
        audio_url = await generate_tts(text, speaker)
        logger.info(f"✅ TTS generated: {audio_url}")
        return {"audio_url": audio_url}
    except Exception as e:
        logger.error(f"❌ TTS generation failed: {e}")
        import traceback
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/dialogue/distribute_single")
async def distribute_dialogue(payload: DialoguePayload, session_id: Optional[str] = Cookie(default=None)):
    """
    Receive dialogue from turn_manager and broadcast to all connected devices

    For web demo: Broadcast to all connected clients
    For hardware: Send to specific device by speaker name

    For is_first=True: Send immediately and device plays
    For is_first=False: Send immediately, then send play_signal 0.1s later

    Tool timing synchronization:
    - "start" timing: Execute when play_signal is sent to Laura (as she begins speaking)
    - "end" timing: Execute when Laura's playback_complete arrives (after she finishes)
    """
    if not session_id or session_id not in scene_managers:
        logger.warning(f"Dialogue distribution for unknown session: {session_id}")
        return {"status": "error", "message": "Unknown session"}

    speaker = payload.speaker

    # Build message for device
    message = {
        "type": "dialogue",
        "speaker": payload.speaker,
        "turn": payload.turn,
        "text": payload.text,
        "is_first": payload.is_first
    }

    # Add visual data if present
    if payload.mood:
        message["mood"] = payload.mood
    if payload.speaking_image:
        message["speaking_image"] = payload.speaking_image
    if payload.idle_image:
        message["idle_image"] = payload.idle_image

    # For web demo: broadcast to ALL connected clients in this session
    # For hardware: send to specific device
    sent_count = 0
    session_connections = ws_connections.get(session_id, {})
    if session_connections:
        for device_name, ws in session_connections.items():
            try:
                await ws.send_text(json.dumps(message))
                sent_count += 1
                logger.info(f"📤 Sent turn {payload.turn} to {device_name} (session: {session_id[:8]}..., is_first={payload.is_first})")
            except Exception as e:
                logger.error(f"Failed to send to {device_name}: {e}")
    else:
        logger.warning(f"⚠️ No devices connected to session {session_id[:8]}... for turn {payload.turn}")

    # Handle tool if present (only Laura has tools)
    if payload.tool and speaker == "laura" and payload.tool.get("action"):
        tool = payload.tool
        timing = tool.get("timing", "end")

        # Store tool with timing info for execution at correct moment (per session)
        if session_id not in pending_tools:
            pending_tools[session_id] = {}
        if payload.turn not in pending_tools[session_id]:
            pending_tools[session_id][payload.turn] = []

        pending_tools[session_id][payload.turn].append({
            "tool": tool,
            "timing": timing
        })
        logger.info(f"🔧 Queued {timing}-timing tool for turn {payload.turn} (session: {session_id[:8]}...): {tool.get('action')} ({len(pending_tools[session_id][payload.turn])} total)")

    # For Turn 1 with "start" timing tools, execute immediately (no play signal needed)
    if payload.is_first and session_id in pending_tools and payload.turn in pending_tools[session_id]:
        tools_for_turn = pending_tools[session_id][payload.turn]
        start_tools = [t for t in tools_for_turn if t["timing"] == "start"]

        if start_tools:
            tool_names = [t['tool'].get('action') for t in start_tools]
            logger.info(f"⭐ LAURA TURN {payload.turn}: Using tools {tool_names} (start timing, Turn 1)")
            for tool_data in start_tools:
                await execute_tool(tool_data["tool"], session_id)

            # Remove executed tools from pending list
            pending_tools[session_id][payload.turn] = [t for t in tools_for_turn if t["timing"] != "start"]
            if not pending_tools[session_id][payload.turn]:
                pending_tools[session_id].pop(payload.turn)

    # For non-first turns, send play signal after 0.1s delay
    # For web demo, we don't need play signals (speech happens automatically)
    # This is kept for hardware gameboy compatibility
    if not payload.is_first and session_connections:
        async def send_play_signal():
            await asyncio.sleep(0.1)
            # Broadcast play signal to all connected devices in this session
            for device_name, ws in session_connections.items():
                try:
                    await ws.send_text(json.dumps({"type": "play", "turn": payload.turn}))
                    logger.info(f"▶️  Sent play_signal to {device_name} for turn {payload.turn} (session: {session_id[:8]}...)")
                except Exception as e:
                    logger.error(f"Failed to send play signal to {device_name}: {e}")

            # If there are "start" timing tools for this turn, execute them now
            if session_id in pending_tools and payload.turn in pending_tools[session_id]:
                tools_for_turn = pending_tools[session_id][payload.turn]
                start_tools = [t for t in tools_for_turn if t["timing"] == "start"]

                if start_tools:
                    tool_names = [t['tool'].get('action') for t in start_tools]
                    logger.info(f"⭐ LAURA TURN {payload.turn}: Using tools {tool_names} (start timing)")
                    for tool_data in start_tools:
                        await execute_tool(tool_data["tool"], session_id)

                    # Remove executed tools from pending list
                    pending_tools[session_id][payload.turn] = [t for t in tools_for_turn if t["timing"] != "start"]
                    if not pending_tools[session_id][payload.turn]:
                        pending_tools[session_id].pop(payload.turn)

        asyncio.create_task(send_play_signal())

    return {"status": "ok", "devices_sent": sent_count, "turn": payload.turn}


@app.post("/api/scene/complete")
async def notify_scene_complete(session_id: Optional[str] = Cookie(default=None)):
    """Notify all connected clients that the scene has completed"""
    if not session_id or session_id not in scene_managers:
        return {"status": "error", "message": "Unknown session"}

    message = {"type": "scene_complete"}

    session_connections = ws_connections.get(session_id, {})
    if session_connections:
        for device_name, ws in session_connections.items():
            try:
                await ws.send_text(json.dumps(message))
                logger.info(f"🏁 Sent scene_complete to {device_name} (session: {session_id[:8]}...)")
            except Exception as e:
                logger.error(f"Failed to send scene_complete to {device_name}: {e}")

    return {"status": "ok", "clients_notified": len(session_connections)}


# WebSocket connections: session_id -> speaker -> websocket
ws_connections: Dict[str, Dict[str, WebSocket]] = {}

# Store tools with timing info: session_id -> turn_number -> list of tools
pending_tools: Dict[str, Dict[int, List[Dict[str, Any]]]] = {}

async def execute_tool(tool: Dict[str, Any], session_id: str):
    """Execute a tool command from Laura - routes to Claude's device for star manipulation"""
    action = tool.get("action")
    parameters = tool.get("parameters", {})

    message = {
        "type": "star_manipulation",
        "action": action,
        "parameters": parameters
    }

    session_connections = ws_connections.get(session_id, {})
    devices_sent = []

    if "claude" in session_connections:
        await session_connections["claude"].send_text(json.dumps(message))
        devices_sent.append("claude_gameboy")

    if "web_client" in session_connections:
        await session_connections["web_client"].send_text(json.dumps(message))
        devices_sent.append("web_client")

    if devices_sent:
        params_str = f" (params: {parameters})" if parameters else ""
        logger.info(f"   ✅ Star manipulation '{action}'{params_str} → {', '.join(devices_sent)} (session: {session_id[:8]}...)")
    else:
        logger.warning(f"   ❌ Star manipulation '{action}' FAILED - No devices connected (session: {session_id[:8]}...)")

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """Direct WebSocket endpoint for browser and gameboy devices"""
    await websocket.accept()
    logger.info("WebSocket client connected")
    speaker = None
    session_id = None

    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            message_type = message.get("type")

            if message_type == "device_registration":
                speaker = message.get("speaker")
                provided_session_id = message.get("session_id")  # Client may provide session_id

                # Allow registration without session_id (will register later when scene starts)
                if not provided_session_id:
                    logger.info(f"📱 Pre-registration from {speaker} (no session yet)")
                    # Send acknowledgment without session_id
                    await websocket.send_text(json.dumps({
                        "type": "registration_confirmed",
                        "speaker": speaker
                    }))
                    # Don't store in ws_connections yet - will register with session when scene starts
                    continue

                # Valid session_id provided
                session_id = provided_session_id

                if speaker:
                    # Create session connections dict if needed
                    if session_id not in ws_connections:
                        ws_connections[session_id] = {}

                    ws_connections[session_id][speaker] = websocket
                    logger.info(f"📱 Device registered: {speaker} (session: {session_id[:8]}...)")

                    # Send confirmation
                    await websocket.send_text(json.dumps({
                        "type": "registration_confirmed",
                        "speaker": speaker,
                        "session_id": session_id
                    }))
                else:
                    logger.error("❌ Registration missing speaker")

            elif message_type == "playback_complete":
                turn = message.get("turn")
                logger.info(f"🔔 Playback complete from {speaker}: Turn {turn} (session: {session_id[:8] if session_id else 'unknown'}...)")

                if not session_id or session_id not in scene_managers:
                    logger.warning(f"Playback complete for unknown session: {session_id}")
                    continue

                # Execute any pending "end" timing tools for this turn
                if session_id in pending_tools and turn in pending_tools[session_id]:
                    tools_for_turn = pending_tools[session_id][turn]
                    end_tools = [t for t in tools_for_turn if t["timing"] == "end"]

                    if end_tools:
                        tool_names = [t['tool'].get('action') for t in end_tools]
                        logger.info(f"⭐ LAURA TURN {turn}: Using tools {tool_names} (end timing)")
                        for tool_data in end_tools:
                            await execute_tool(tool_data["tool"], session_id)

                        # Remove executed tools from pending list
                        pending_tools[session_id][turn] = [t for t in tools_for_turn if t["timing"] != "end"]
                        if not pending_tools[session_id][turn]:
                            pending_tools[session_id].pop(turn)

                # Forward to orchestrator
                manager = scene_managers[session_id]
                if manager.state == SceneState.ACTIVE and turn is not None:
                    if manager.orchestrator:
                        asyncio.create_task(manager.orchestrator.handle_playback_complete(turn))

    except WebSocketDisconnect:
        logger.info(f"📱 Device disconnected: {speaker} (session: {session_id[:8] if session_id else 'unknown'}...)")
        if session_id and speaker and session_id in ws_connections:
            if speaker in ws_connections[session_id]:
                del ws_connections[session_id][speaker]
            # Clean up empty session connection dicts
            if not ws_connections[session_id]:
                del ws_connections[session_id]

if __name__ == "__main__":
    import os
    port = int(os.getenv("PORT", 7860))  # HF default or 8787 local

    # Suppress verbose logging
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)

    print("🎭 Starting Scene Server (Director-First Architecture) - DEMO")
    print(f"📍 API will be available at http://localhost:{port}")
    print("🎬 Director guidance: " + ("Enabled" if DIRECTOR_API_KEY else "Disabled (using fallback)"))
    print("💾 Character caching: Enabled")
    print("\nReady for scene orchestration...")

    uvicorn.run(app, host="0.0.0.0", port=port, access_log=False)