#!/usr/bin/env python3
"""
Scene Server - Director-First Architecture
Coordinates scene orchestration with proper character loading and caching
"""

import asyncio
import logging
from typing import Dict, Any, Optional, List
from enum import Enum

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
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

class SceneManager:
    """Main scene management server"""

    def __init__(self):
        self.orchestrator: Optional[TurnManager] = None
        self.state = SceneState.IDLE
        self.current_scene_id: Optional[str] = None
        self.loaded_agents = {}

    async def start_scene(self, scene_params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Start a new scene with director guidance and character context

        Args:
            scene_params: Scene configuration from iOS

        Returns:
            Status dict
        """
        if self.state != SceneState.IDLE:
            raise HTTPException(status_code=400, detail="A scene is already active")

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
            participants = scene_params.get("participants") or ["claude", "laura"]  # Handle None case
            intensity = scene_params.get("intensity", "medium")
            max_turns = scene_params.get("max_turns", 6)

            # Launch agent services as subprocesses
            agent_service_urls = {}

            if "claude" in participants:
                logger.info("Starting Claude agent service on port 8001...")
                # Set API key in environment for subprocess
                import os
                os.environ["CLAUDE_API_KEY"] = claude_api_key

                # Launch Claude agent service
                import subprocess
                self.claude_process = subprocess.Popen(
                    ["python", "scene_manager/agents/claude_agent_service.py"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE
                )
                agent_service_urls["claude"] = "http://localhost:8001"

                # Wait for service to be ready
                import httpx
                import asyncio
                for _ in range(10):  # Try for 5 seconds
                    try:
                        async with httpx.AsyncClient() as client:
                            response = await client.get("http://localhost:8001/health")
                            if response.status_code == 200:
                                logger.info("✅ Claude agent service is ready")
                                break
                    except:
                        await asyncio.sleep(0.5)

            if "laura" in participants:
                logger.info("Starting Laura agent service on port 8002...")
                # Set API key in environment for subprocess
                import os
                os.environ["LAURA_API_KEY"] = laura_api_key

                # Launch Laura agent service
                import subprocess
                self.laura_process = subprocess.Popen(
                    ["python", "scene_manager/agents/laura_agent_service.py"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE
                )
                agent_service_urls["laura"] = "http://localhost:8002"

                # Wait for service to be ready
                import httpx
                import asyncio
                for _ in range(10):  # Try for 5 seconds
                    try:
                        async with httpx.AsyncClient() as client:
                            response = await client.get("http://localhost:8002/health")
                            if response.status_code == 200:
                                logger.info("✅ Laura agent service is ready")
                                break
                    except:
                        await asyncio.sleep(0.5)

            logger.info(f"Agent services running: {list(agent_service_urls.keys())}")

            # Create turn manager with Director-first architecture
            self.orchestrator = TurnManager(
                director_api_key=director_api_key,  # Director is the brain
                agent_service_urls=agent_service_urls,  # URLs to agent services
                max_turns=max_turns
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

            # Terminate agent service subprocesses
            if hasattr(self, 'claude_process') and self.claude_process:
                logger.info("Terminating Claude agent service...")
                self.claude_process.terminate()
                try:
                    self.claude_process.wait(timeout=5)
                except:
                    self.claude_process.kill()
                self.claude_process = None

            if hasattr(self, 'laura_process') and self.laura_process:
                logger.info("Terminating Laura agent service...")
                self.laura_process.terminate()
                try:
                    self.laura_process.wait(timeout=5)
                except:
                    self.laura_process.kill()
                self.laura_process = None

            # Clear loaded agents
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

    async def continue_scene(self, additional_turns: int = 6) -> Dict[str, Any]:
        """
        Continue a finished scene with additional turns
        Works with TurnManager's event-driven architecture

        Args:
            additional_turns: Number of additional turns to add

        Returns:
            Status dict
        """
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
                "new_max_turns": self.orchestrator.max_turns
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

# Global scene manager instance
scene_manager = SceneManager()

# FastAPI app with lifespan management
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🎭 Scene Server starting...")
    yield
    logger.info("🎭 Scene Server shutting down...")
    if scene_manager.state != SceneState.IDLE:
        await scene_manager.stop_scene()

app = FastAPI(title="Scene Server", version="3.0.0", lifespan=lifespan)

# Mount static files for web interface
app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/agents", StaticFiles(directory="agents"), name="agents")

# Request models
class StartSceneRequest(BaseModel):
    topic: str = "general conversation"
    participants: Optional[List[str]] = None
    intensity: str = "medium"  # low/medium/high
    max_turns: int = 6  # Default scene length
    claude_api_key: Optional[str] = None
    laura_api_key: Optional[str] = None
    director_api_key: Optional[str] = None

# API Endpoints
@app.get("/")
async def root():
    """Serve the web interface"""
    return FileResponse("static/index.html")

@app.post("/scene/start")
async def start_scene_endpoint(request: StartSceneRequest):
    """Start a new enhanced scene with director and character context"""
    return await scene_manager.start_scene(request.model_dump())

@app.post("/scene/stop")
async def stop_scene_endpoint():
    """Stop the current scene"""
    return await scene_manager.stop_scene()

@app.post("/scene/continue")
async def continue_scene_endpoint(request: dict):
    """Continue a stopped scene with additional turns"""
    additional_turns = request.get("additional_turns", 6)
    return await scene_manager.continue_scene(additional_turns)

@app.get("/scene/status")
async def get_status_endpoint():
    """Get current scene status"""
    return scene_manager.get_status()

# Webhook for playback events
@app.post("/playback_complete")
async def playback_complete_webhook(request: dict):
    """
    Webhook for playback completion events from gameboy devices
    Drives the N+2 generation pattern
    """
    try:
        completed_turn = request.get("turn")
        from_device = request.get("from_device")

        logger.info(f"📨 Playback complete: turn {completed_turn} from {from_device}")

        if scene_manager.state == SceneState.ACTIVE and completed_turn is not None:
            if scene_manager.orchestrator:
                # Forward to orchestrator for N+2 generation (NON-BLOCKING)
                asyncio.create_task(scene_manager.orchestrator.handle_playback_complete(completed_turn))
                return {"status": "acknowledged", "turn": completed_turn}

        logger.debug(f"Ignoring playback_complete: state={scene_manager.state.value}, turn={completed_turn}")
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
    return {
        "status": "healthy",
        "service": "Scene Server v3.0",
        "mode": "director-guided with character caching",
        "scene_active": scene_manager.state == SceneState.ACTIVE,
        "features": {
            "director": DIRECTOR_API_KEY is not None,
            "caching": True,
            "character_context": True
        }
    }


@app.get("/api/tts")
async def get_tts_audio(text: str, speaker: str):
    """Generate or retrieve cached TTS audio using ElevenLabs"""
    try:
        audio_url = await generate_tts(text, speaker)
        return {"audio_url": audio_url}
    except Exception as e:
        logger.error(f"TTS generation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.websocket("/ws")
async def websocket_proxy(websocket: WebSocket):
    """
    WebSocket proxy to gameboy_hub
    HuggingFace only exposes port 7860, so we proxy WebSocket connections to gameboy_hub on localhost:7861
    """
    await websocket.accept()
    logger.info("WebSocket client connected, proxying to gameboy_hub on localhost:7861")

    try:
        # Connect to gameboy_hub
        async with websockets.connect("ws://localhost:7861/ws") as hub_ws:
            # Create bidirectional proxy
            async def forward_to_hub():
                try:
                    while True:
                        data = await websocket.receive_text()
                        await hub_ws.send(data)
                except WebSocketDisconnect:
                    logger.info("Client disconnected")
                    return  # Clean exit
                except Exception as e:
                    logger.error(f"Error forwarding to hub: {e}")
                    return

            async def forward_to_client():
                try:
                    async for message in hub_ws:
                        await websocket.send_text(message)
                except Exception as e:
                    logger.error(f"Error forwarding to client: {e}")
                    return

            # Run both directions concurrently, cancel both if either finishes
            await asyncio.gather(forward_to_hub(), forward_to_client(), return_exceptions=True)

    except Exception as e:
        logger.error(f"WebSocket proxy error: {e}")
    finally:
        await websocket.close()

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