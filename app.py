#!/usr/bin/env python3
"""
BattleBots AI Theater - Complete Self-Contained Application
All functionality embedded in one file for HuggingFace deployment
"""

import asyncio
import logging
import json
import os
import sys
import time
import subprocess
import glob
import hashlib
from pathlib import Path
from dataclasses import dataclass
from typing import Dict, Any, Optional, List
from enum import Enum

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import uvicorn
from contextlib import asynccontextmanager
import httpx

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Import secrets for API keys
try:
    from scene_manager_secrets import CLAUDE_API_KEY, LAURA_API_KEY, DIRECTOR_API_KEY
    logger.info(f"✅ Loaded API keys from scene_manager_secrets.py")
except ImportError:
    CLAUDE_API_KEY = os.environ.get("CLAUDE_API_KEY")
    LAURA_API_KEY = os.environ.get("LAURA_API_KEY")
    DIRECTOR_API_KEY = os.environ.get("DIRECTOR_API_KEY") or os.environ.get("ANTHROPIC_API_KEY")
    if CLAUDE_API_KEY and LAURA_API_KEY:
        logger.info(f"✅ Loaded API keys from environment variables")
    else:
        logger.warning("⚠️  Missing API keys in environment - scene start will fail")

# ElevenLabs configuration
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY")
VOICE_IDS = {
    "laura": "qEwI395unGwWV1dn3Y65",
    "claude": "uY96J30mUhYUIymmD5cu"
}
AUDIO_DIR = Path("/tmp/audio")
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

# ============================================================================
# TTS SERVICE
# ============================================================================

async def generate_tts(text: str, speaker: str) -> str:
    """Generate TTS audio using ElevenLabs"""
    voice_id = VOICE_IDS.get(speaker)
    if not voice_id:
        raise ValueError(f"Unknown speaker: {speaker}")

    content_hash = hashlib.md5(f"{speaker}:{text}".encode()).hexdigest()
    filename = f"{content_hash}.mp3"
    filepath = AUDIO_DIR / filename

    if filepath.exists():
        return f"/tmp/audio/{filename}"

    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    headers = {
        "xi-api-key": ELEVENLABS_API_KEY,
        "Content-Type": "application/json"
    }
    payload = {
        "text": text,
        "model_id": "eleven_flash_v2_5",
        "voice_settings": {"stability": 0.5, "similarity_boost": 0.75}
    }

    async with httpx.AsyncClient() as client:
        response = await client.post(url, json=payload, headers=headers, timeout=30.0)
        response.raise_for_status()
        with open(filepath, 'wb') as f:
            f.write(response.content)

    return f"/tmp/audio/{filename}"

# ============================================================================
# DIRECTOR AGENT (embedded)
# ============================================================================

class DirectorAgent:
    """Scene Director - embedded in scene_server"""

    def __init__(self, model: str = "claude-sonnet-4-5"):
        self.api_key = DIRECTOR_API_KEY
        self.model = model
        self.topic = ""
        self.participants = []
        self.scene_objective = ""
        logger.info("🎬 Scene Director Agent initialized")

    async def initialize_scene(self, topic: str, participants: List[str], intensity: str = "medium") -> Dict[str, Any]:
        """Analyze scene and create plan"""
        self.topic = topic
        self.participants = participants

        # Import adapter for LLM calls
        from anthropic_adapter import AnthropicAdapter

        if not self.api_key:
            raise ValueError("Director API key is missing")

        adapter = AnthropicAdapter(api_key=self.api_key, model=self.model)

        analysis_prompt = f"""You are a TV director setting up a quick comedic scene.

USER INPUT: {topic}
CHARACTERS: {', '.join(participants)}

Output as JSON:
{{
    "setting": "Physical location",
    "scene_objective": "What should happen",
    "first_speaker": "{participants[0]}"
}}"""

        try:
            response = await adapter.generate_response(
                messages=[{"role": "user", "content": analysis_prompt}],
                system_prompt="You are a director who outputs only valid JSON. Never wrap JSON in markdown code blocks.",
                max_tokens=1024,
                temperature=0.8
            )

            raw_content = response.get("content", "")

            # Strip markdown code blocks
            if raw_content.strip().startswith("```"):
                raw_content = raw_content.strip()
                if raw_content.startswith("```json"):
                    raw_content = raw_content[7:]
                elif raw_content.startswith("```"):
                    raw_content = raw_content[3:]
                if raw_content.endswith("```"):
                    raw_content = raw_content[:-3]
                raw_content = raw_content.strip()

            try:
                scene_plan = json.loads(raw_content if raw_content else "{}")
            except json.JSONDecodeError:
                scene_plan = {
                    "setting": "their usual location",
                    "scene_objective": f"A conversation about {topic}",
                    "first_speaker": participants[0]
                }

            self.scene_objective = scene_plan.get("scene_objective", f"A conversation about {topic}")
            logger.info(f"🎬 Director's objective: {self.scene_objective}")

            return scene_plan

        except Exception as e:
            logger.error(f"🚨 Director failed: {e}")
            raise

# ============================================================================
# TURN MANAGER (embedded)
# ============================================================================

@dataclass
class DialogueExchange:
    """Single turn of dialogue"""
    turn_number: int
    speaker: str
    text: str
    next_speaker: str
    generated_at: float
    distributed_at: Optional[float] = None
    mood: Optional[str] = None
    speaking_image: Optional[str] = None
    idle_image: Optional[str] = None
    tool: Optional[Dict[str, Any]] = None

class TurnManager:
    """Turn orchestrator - embedded in scene_server"""

    def __init__(self, director_api_key: str, agent_service_urls: Dict[str, str], max_turns: int = 8):
        self.director = DirectorAgent()
        self.agent_service_urls = agent_service_urls
        self.max_turns = max_turns
        self.topic = ""
        self.participants = list(agent_service_urls.keys())
        self.exchanges: Dict[int, DialogueExchange] = {}
        self.conversation_history: List[Dict[str, str]] = []
        self.scene_active = False
        self.stop_event = asyncio.Event()
        self.last_completed_turn = 0
        self.last_distributed_turn = 0
        self.first_speaker = None
        self.scene_objective = None
        logger.info(f"🎬 Turn Manager initialized with agents: {list(agent_service_urls.keys())}")

    async def run_scene(self, topic: str, participants: Optional[List[str]] = None, intensity: str = "medium") -> bool:
        """Run a scene"""
        try:
            self.scene_active = True
            self.topic = topic
            self.participants = list(self.agent_service_urls.keys())
            self.stop_event.clear()

            logger.info("="*50)
            logger.info(f"🎬 STARTING SCENE: {topic}")
            logger.info("="*50)

            # Director plans scene
            scene_plan = await self.director.initialize_scene(topic, self.participants, intensity)
            self.first_speaker = scene_plan.get('first_speaker', self.participants[0])
            self.scene_objective = scene_plan.get('scene_objective', topic)

            # Generate and distribute Turn 1
            turn1_exchange = await self._generate_turn(1)
            await self._distribute_turn(turn1_exchange, is_first=True)

            logger.info("✅ Scene started - Turn 1 distributed")

            await self.stop_event.wait()
            logger.info("🏁 Scene complete!")
            return True

        except Exception as e:
            logger.error(f"Scene failed: {e}", exc_info=True)
            return False
        finally:
            self.scene_active = False

    async def _generate_turn(self, turn: int) -> DialogueExchange:
        """Generate a single turn"""
        # Determine speaker
        if turn == 1:
            speaker = self.first_speaker
        else:
            if self.exchanges and (turn - 1) in self.exchanges:
                last_speaker = self.exchanges[turn - 1].speaker
                others = [p for p in self.participants if p != last_speaker]
                speaker = others[0] if others else self.participants[0]
            else:
                speaker = self.participants[0]

        logger.info(f"\n--- TURN {turn}: {speaker} ---")

        agent_url = self.agent_service_urls.get(speaker)
        if not agent_url:
            raise ValueError(f"Agent service URL for {speaker} not found")

        # Build visual context for Claude if Laura used a tool
        visual_context = None
        if speaker == "claude" and (turn - 1) in self.exchanges:
            prev_exchange = self.exchanges[turn - 1]
            if prev_exchange.tool and prev_exchange.tool.get("action"):
                action = prev_exchange.tool["action"]
                tool_descriptions = {
                    "shrink": "shrunk your display to tiny size",
                    "spin_out": "made your display spin wildly",
                    "drill": "froze you in place while spinning",
                    "corner_trap": "trapped you in the corner",
                    "color": "changed your color",
                    "opacity": "made you semi-transparent"
                }
                effect = tool_descriptions.get(action, f"used {action} on your display")
                visual_context = f"VISUAL CONTEXT: Laura just {effect}. React naturally."

        prompt_payload = {
            "prompt": self._build_prompt(),
            "scene_context": f"Topic: {self.topic}\nObjective: {self.scene_objective}",
            "private_direction": visual_context,
            "participants": self.participants,
            "conversation_history": self.conversation_history,
            "turn": turn
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{agent_url}/generate_response",
                    json=prompt_payload,
                    timeout=httpx.Timeout(30.0)
                )
                response.raise_for_status()
                agent_response = response.json()

            response_text = agent_response.get("response_text")
            next_speaker = agent_response.get("next_speaker")
            mood = agent_response.get("mood")
            speaking_image = agent_response.get("speaking_image")
            idle_image = agent_response.get("idle_image")
            tool = agent_response.get("tool")
            is_error = agent_response.get("error", False)

            if is_error:
                logger.error(f"❌ Agent returned error: {response_text}")
                self.scene_active = False
                self.stop_event.set()

            if tool:
                logger.info(f"✅ Generated with tool: {tool.get('action')}")
            else:
                logger.info(f"✅ Generated: {response_text[:80]}...")

            exchange = DialogueExchange(
                turn_number=turn,
                speaker=speaker,
                text=response_text,
                next_speaker=next_speaker,
                generated_at=time.time(),
                mood=mood,
                speaking_image=speaking_image,
                idle_image=idle_image,
                tool=tool
            )

            self.exchanges[turn] = exchange
            self.conversation_history.append({"role": "assistant", "content": response_text})

            # Cascade: trigger next turn generation
            next_turn = turn + 1
            if next_turn <= self.max_turns and next_turn not in self.exchanges:
                logger.info(f"🔄 Cascade: Turn {turn} → triggering Turn {next_turn}")
                asyncio.create_task(self._generate_turn(next_turn))

            return exchange

        except Exception as e:
            logger.error(f"Failed to generate turn {turn}: {e}", exc_info=True)
            raise

    def _build_prompt(self) -> str:
        """Build minimal prompt for agent"""
        lines = []
        if self.exchanges:
            lines.append("Recent conversation:")
            recent_turns = sorted([t for t in self.exchanges.keys()])[-6:]
            for turn_num in recent_turns:
                exchange = self.exchanges[turn_num]
                lines.append(f"{exchange.speaker.upper()}: {exchange.text}")
            lines.append("")

        lines.append("Generate your next line of dialogue.")
        lines.append("Keep it brief and in character.")
        return "\n".join(lines)

    async def _distribute_turn(self, exchange: DialogueExchange, is_first: bool = False):
        """Send turn to devices"""
        try:
            hub_url = "http://localhost:7860/api/dialogue/distribute_single"

            payload = {
                "speaker": exchange.speaker,
                "turn": exchange.turn_number,
                "text": exchange.text,
                "is_first": is_first,
            }

            if exchange.mood:
                payload["mood"] = exchange.mood
            if exchange.speaking_image:
                payload["speaking_image"] = exchange.speaking_image
            if exchange.idle_image:
                payload["idle_image"] = exchange.idle_image
            if exchange.tool:
                payload["tool"] = exchange.tool

            async with httpx.AsyncClient() as client:
                response = await client.post(hub_url, json=payload, timeout=httpx.Timeout(10.0))

                if response.status_code == 200:
                    exchange.distributed_at = time.time()
                    self.last_distributed_turn = exchange.turn_number
                    logger.info(f"📤 Distributed turn {exchange.turn_number}")
                else:
                    logger.error(f"Failed to distribute: {response.status_code}")

        except Exception as e:
            logger.error(f"Distribution error: {e}")

    async def handle_playback_complete(self, completed_turn: int):
        """Handle playback completion - distribute next turn"""
        self.last_completed_turn = max(self.last_completed_turn, completed_turn)
        logger.info(f"🔔 Turn {completed_turn} playback complete")

        next_turn_to_distribute = completed_turn + 1
        if next_turn_to_distribute <= self.max_turns:
            if next_turn_to_distribute in self.exchanges:
                exchange_to_distribute = self.exchanges[next_turn_to_distribute]
                if not exchange_to_distribute.distributed_at:
                    await self._distribute_turn(exchange_to_distribute, is_first=False)
            else:
                logger.warning(f"⏳ Turn {next_turn_to_distribute} not ready, waiting...")
                for _ in range(100):
                    if next_turn_to_distribute in self.exchanges:
                        await self._distribute_turn(self.exchanges[next_turn_to_distribute], is_first=False)
                        break
                    await asyncio.sleep(0.1)
        elif completed_turn == self.max_turns:
            logger.info(f"🏁 Final turn complete")
            self.stop_event.set()

    async def stop(self):
        """Stop the scene"""
        logger.info("🛑 Stopping scene...")
        self.scene_active = False
        self.stop_event.set()

    def get_status(self) -> Dict[str, Any]:
        """Get scene status"""
        return {
            "active": self.scene_active,
            "topic": self.topic,
            "participants": self.participants,
            "turns_completed": self.last_completed_turn,
            "turns_distributed": self.last_distributed_turn,
            "max_turns": self.max_turns
        }

# ============================================================================
# SCENE MANAGER
# ============================================================================

class SceneState(Enum):
    IDLE = "idle"
    ACTIVE = "active"
    STOPPING = "stopping"

class SceneManager:
    """Main scene management"""

    def __init__(self):
        self.orchestrator: Optional[TurnManager] = None
        self.state = SceneState.IDLE
        self.current_scene_id: Optional[str] = None
        self.loaded_agents = {}

    async def start_scene(self, scene_params: Dict[str, Any]) -> Dict[str, Any]:
        """Start a new scene"""
        if self.state != SceneState.IDLE:
            raise HTTPException(status_code=400, detail="A scene is already active")

        logger.info(f"🎭 Starting scene: {scene_params.get('topic')}")

        try:
            claude_api_key = scene_params.get("claude_api_key") or CLAUDE_API_KEY
            laura_api_key = scene_params.get("laura_api_key") or LAURA_API_KEY
            director_api_key = scene_params.get("director_api_key") or DIRECTOR_API_KEY

            if not claude_api_key or not laura_api_key or not director_api_key:
                raise ValueError("Missing API keys")

            # Get ports from environment
            claude_port = os.getenv("CLAUDE_AGENT_PORT", "8001")
            laura_port = os.getenv("LAURA_AGENT_PORT", "8002")

            agent_service_urls = {
                "claude": f"http://localhost:{claude_port}",
                "laura": f"http://localhost:{laura_port}"
            }

            topic = scene_params.get("topic", "a friendly debate")
            max_turns = scene_params.get("max_turns", 6)

            self.orchestrator = TurnManager(
                director_api_key=director_api_key,
                agent_service_urls=agent_service_urls,
                max_turns=max_turns
            )

            self.state = SceneState.ACTIVE

            # Run scene in background
            asyncio.create_task(self.orchestrator.run_scene(
                topic=topic,
                intensity=scene_params.get("intensity", "medium")
            ))

            return {"status": "started", "topic": topic, "max_turns": max_turns}

        except Exception as e:
            logger.error(f"Error starting scene: {e}")
            self.state = SceneState.IDLE
            return {"status": "error", "message": str(e)}

    async def stop_scene(self) -> Dict[str, Any]:
        """Stop current scene"""
        if self.state != SceneState.ACTIVE or not self.orchestrator:
            return {"status": "error", "message": "No active scene"}

        try:
            logger.info("🛑 Stopping scene...")
            self.state = SceneState.STOPPING
            await self.orchestrator.stop()
            self.state = SceneState.IDLE
            self.orchestrator = None
            return {"status": "stopped"}

        except Exception as e:
            logger.error(f"Error stopping scene: {e}")
            return {"status": "error", "message": str(e)}

    def get_status(self) -> Dict[str, Any]:
        """Get current status"""
        base_status = {
            "state": self.state.value,
            "scene_id": self.current_scene_id,
            "loaded_agents": list(self.loaded_agents.keys())
        }

        if self.state == SceneState.ACTIVE and self.orchestrator:
            orchestrator_status = self.orchestrator.get_status()
            return {**base_status, **orchestrator_status}

        return base_status

# ============================================================================
# FASTAPI APP
# ============================================================================

scene_manager = SceneManager()

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🎭 Scene Server starting...")
    yield
    logger.info("🎭 Scene Server shutting down...")
    if scene_manager.state != SceneState.IDLE:
        await scene_manager.stop_scene()

app = FastAPI(title="Scene Server", version="4.0.0", lifespan=lifespan)

# Mount static files
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
static_dir = os.path.join(BASE_DIR, "static")
logger.info(f"📁 BASE_DIR: {BASE_DIR}")
logger.info(f"📁 Static dir: {static_dir}")
logger.info(f"📁 Static dir exists: {os.path.exists(static_dir)}")
if os.path.exists(static_dir):
    logger.info(f"📁 Static files: {os.listdir(static_dir)}")
app.mount("/static", StaticFiles(directory=static_dir), name="static")
app.mount("/agents", StaticFiles(directory=os.path.join(BASE_DIR, "agents")), name="agents")
app.mount("/tmp/audio", StaticFiles(directory=str(AUDIO_DIR)), name="audio")

# Request models
class StartSceneRequest(BaseModel):
    topic: str = "general conversation"
    participants: Optional[List[str]] = None
    intensity: str = "medium"
    max_turns: int = 6
    claude_api_key: Optional[str] = None
    laura_api_key: Optional[str] = None
    director_api_key: Optional[str] = None

class DialoguePayload(BaseModel):
    speaker: str
    turn: int
    text: str
    is_first: bool
    mood: str = None
    speaking_image: str = None
    idle_image: str = None
    tool: Dict = None

# WebSocket connections and tool tracking
ws_connections: Dict[str, WebSocket] = {}
pending_tools: Dict[int, List[Dict[str, Any]]] = {}

async def execute_tool(tool: Dict[str, Any]):
    """Execute a tool command"""
    action = tool.get("action")
    parameters = tool.get("parameters", {})

    message = {
        "type": "star_manipulation",
        "action": action,
        "parameters": parameters
    }

    devices_sent = []
    if "claude" in ws_connections:
        await ws_connections["claude"].send_text(json.dumps(message))
        devices_sent.append("claude")
    if "web_client" in ws_connections:
        await ws_connections["web_client"].send_text(json.dumps(message))
        devices_sent.append("web_client")

    if devices_sent:
        logger.info(f"   ✅ Star manipulation '{action}' → {', '.join(devices_sent)}")

# API Endpoints
@app.get("/")
async def root():
    """Serve web interface"""
    static_path = os.path.join(os.path.dirname(__file__), "static", "index.html")
    return FileResponse(static_path)

@app.post("/scene/start")
async def start_scene_endpoint(request: StartSceneRequest):
    """Start a scene"""
    return await scene_manager.start_scene(request.model_dump())

@app.post("/scene/stop")
async def stop_scene_endpoint():
    """Stop the scene"""
    return await scene_manager.stop_scene()

@app.get("/scene/status")
async def get_status_endpoint():
    """Get scene status"""
    return scene_manager.get_status()

@app.post("/playback_complete")
async def playback_complete_webhook(request: dict):
    """Handle playback completion"""
    try:
        completed_turn = request.get("turn")
        from_device = request.get("from_device")

        logger.info(f"📨 Playback complete: turn {completed_turn} from {from_device}")

        if scene_manager.state == SceneState.ACTIVE and completed_turn is not None:
            if scene_manager.orchestrator:
                asyncio.create_task(scene_manager.orchestrator.handle_playback_complete(completed_turn))
                return {"status": "acknowledged", "turn": completed_turn}

        return {"status": "ignored"}

    except Exception as e:
        logger.error(f"Error handling playback_complete: {e}")
        return {"status": "error", "message": str(e)}

@app.get("/api/tts")
async def get_tts_audio(text: str, speaker: str):
    """Generate TTS audio"""
    try:
        audio_url = await generate_tts(text, speaker)
        return {"audio_url": audio_url}
    except Exception as e:
        logger.error(f"❌ TTS generation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/dialogue/distribute_single")
async def distribute_dialogue(payload: DialoguePayload):
    """Distribute dialogue to connected devices"""
    speaker = payload.speaker

    message = {
        "type": "dialogue",
        "speaker": payload.speaker,
        "turn": payload.turn,
        "text": payload.text,
        "is_first": payload.is_first
    }

    if payload.mood:
        message["mood"] = payload.mood
    if payload.speaking_image:
        message["speaking_image"] = payload.speaking_image
    if payload.idle_image:
        message["idle_image"] = payload.idle_image

    sent_count = 0
    if ws_connections:
        for device_name, ws in ws_connections.items():
            try:
                await ws.send_text(json.dumps(message))
                sent_count += 1
                logger.info(f"📤 Sent turn {payload.turn} to {device_name}")
            except Exception as e:
                logger.error(f"Failed to send to {device_name}: {e}")

    # Handle tool queueing
    if payload.tool and speaker == "laura" and payload.tool.get("action"):
        tool = payload.tool
        timing = tool.get("timing", "end")

        if payload.turn not in pending_tools:
            pending_tools[payload.turn] = []

        pending_tools[payload.turn].append({"tool": tool, "timing": timing})
        logger.info(f"🔧 Queued {timing}-timing tool for turn {payload.turn}: {tool.get('action')}")

    # Execute start-timing tools for Turn 1
    if payload.is_first and payload.turn in pending_tools:
        tools_for_turn = pending_tools[payload.turn]
        start_tools = [t for t in tools_for_turn if t["timing"] == "start"]

        if start_tools:
            for tool_data in start_tools:
                await execute_tool(tool_data["tool"])

            pending_tools[payload.turn] = [t for t in tools_for_turn if t["timing"] != "start"]
            if not pending_tools[payload.turn]:
                pending_tools.pop(payload.turn)

    # Send play signal for non-first turns
    if not payload.is_first and ws_connections:
        async def send_play_signal():
            await asyncio.sleep(0.1)
            for device_name, ws in ws_connections.items():
                try:
                    await ws.send_text(json.dumps({"type": "play", "turn": payload.turn}))
                    logger.info(f"▶️  Sent play_signal to {device_name}")
                except Exception as e:
                    logger.error(f"Failed to send play signal: {e}")

            # Execute start-timing tools now
            if payload.turn in pending_tools:
                tools_for_turn = pending_tools[payload.turn]
                start_tools = [t for t in tools_for_turn if t["timing"] == "start"]

                if start_tools:
                    for tool_data in start_tools:
                        await execute_tool(tool_data["tool"])

                    pending_tools[payload.turn] = [t for t in tools_for_turn if t["timing"] != "start"]
                    if not pending_tools[payload.turn]:
                        pending_tools.pop(payload.turn)

        asyncio.create_task(send_play_signal())

    return {"status": "ok", "devices_sent": sent_count, "turn": payload.turn}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for devices"""
    await websocket.accept()
    logger.info("WebSocket client connected")
    speaker = None

    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            message_type = message.get("type")

            if message_type == "device_registration":
                speaker = message.get("speaker")
                if speaker:
                    ws_connections[speaker] = websocket
                    logger.info(f"📱 Device registered: {speaker}")

            elif message_type == "playback_complete":
                turn = message.get("turn")
                logger.info(f"🔔 Playback complete from {speaker}: Turn {turn}")

                # Execute end-timing tools
                if turn in pending_tools:
                    tools_for_turn = pending_tools[turn]
                    end_tools = [t for t in tools_for_turn if t["timing"] == "end"]

                    if end_tools:
                        for tool_data in end_tools:
                            await execute_tool(tool_data["tool"])

                        pending_tools[turn] = [t for t in tools_for_turn if t["timing"] != "end"]
                        if not pending_tools[turn]:
                            pending_tools.pop(turn)

                # Forward to orchestrator
                if scene_manager.state == SceneState.ACTIVE and turn is not None:
                    if scene_manager.orchestrator:
                        asyncio.create_task(scene_manager.orchestrator.handle_playback_complete(turn))

    except WebSocketDisconnect:
        logger.info(f"📱 Device disconnected: {speaker}")
        if speaker and speaker in ws_connections:
            del ws_connections[speaker]

@app.get("/health")
async def health_check():
    """Health check"""
    return {
        "status": "healthy",
        "service": "Scene Server v4.0 (Consolidated)",
        "scene_active": scene_manager.state == SceneState.ACTIVE
    }

def start_agent_service(name, command, port):
    """Start an agent service in the background"""
    logger.info(f"Starting {name} on port {port}...")

    env = os.environ.copy()
    process = subprocess.Popen(
        command,
        shell=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        env=env
    )

    time.sleep(1)

    if process.poll() is not None:
        stdout, stderr = process.communicate()
        logger.error(f"❌ {name} failed to start!")
        logger.error(f"STDOUT: {stdout}")
        logger.error(f"STDERR: {stderr}")
        raise RuntimeError(f"{name} failed to start")

    logger.info(f"✅ {name} started (PID: {process.pid})")
    return process

def main():
    """Start agent services and then run FastAPI server"""
    services = []

    try:
        # Clear old logs
        for log_file in glob.glob("/tmp/*.log"):
            try:
                os.remove(log_file)
            except:
                pass

        # Log API key presence
        logger.info(f"CLAUDE_API_KEY present: {bool(os.environ.get('CLAUDE_API_KEY'))}")
        logger.info(f"LAURA_API_KEY present: {bool(os.environ.get('LAURA_API_KEY'))}")

        logger.info("🎭 Starting BattleBots AI Theater services...")

        # Set agent port environment variables
        os.environ["CLAUDE_AGENT_PORT"] = "8001"
        os.environ["LAURA_AGENT_PORT"] = "8002"

        # Start agent services
        services.append(start_agent_service(
            "Claude Agent",
            "python agents/claude_agent.py",
            8001
        ))

        services.append(start_agent_service(
            "Laura Agent",
            "python agents/laura_agent.py",
            8002
        ))

        # Start main FastAPI server
        logger.info("Starting main FastAPI server on port 7860...")
        port = int(os.getenv("PORT", 7860))
        logging.getLogger("httpx").setLevel(logging.WARNING)
        logging.getLogger("uvicorn.access").setLevel(logging.WARNING)

        print("🎭 BattleBots AI Theater (Consolidated App)")
        print(f"📍 Port: {port}")
        print("✅ All scene logic embedded in app.py")

        uvicorn.run(app, host="0.0.0.0", port=port, access_log=False)

    except KeyboardInterrupt:
        logger.info("\n🛑 Shutting down services...")
        for service in services:
            service.terminate()
        sys.exit(0)
    except Exception as e:
        logger.error(f"Error starting services: {e}")
        for service in services:
            service.terminate()
        sys.exit(1)

if __name__ == "__main__":
    main()
