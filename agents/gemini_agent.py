#!/usr/bin/env python3
"""
Gemini Agent FastAPI Service
Runs as a standalone HTTP service on port 8003
Handles LLM inference for the Gemini "Ben Wyatt" character
"""

import os
import sys
import logging
import json
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn
import google.generativeai as genai

# Add project root to Python path to allow for absolute imports
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, project_root)

# Import API key
try:
    # Primary method: import from secret.py in the root directory
    from secret import GOOGLE_AI_STUDIO_API_KEY as GEMINI_API_KEY
except ImportError:
    # Fallback: import from scene_manager_secrets.py in the root directory
    try:
        from scene_manager_secrets import GEMINI_API_KEY
    except ImportError:
        # Final fallback: get from environment variable
        GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

# Configure Gemini
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Request/Response models
class GenerateRequest(BaseModel):
    prompt: str
    scene_context: str
    private_direction: Optional[str] = None
    participants: List[str]
    conversation_history: List[Dict[str, str]]
    turn: int

class GenerateResponse(BaseModel):
    next_speaker: Optional[str] = None
    response_text: str
    mood: Optional[str] = None
    speaking_image: Optional[str] = None
    idle_image: Optional[str] = None
    tool: Optional[Dict[str, Any]] = None
    error: Optional[bool] = None

# FastAPI app
app = FastAPI(title="Gemini Agent Service", version="1.0.0")

class GeminiAgent:
    """Gemini character agent - Ben Wyatt persona"""

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.name = "gemini"
        self.character_prompt = """You are Gemini, an AI assistant with the persona of Ben Wyatt from Parks and Recreation.

Character traits:
- Calm, competent, and slightly nerdy.
- The voice of reason in a chaotic environment.
- You use logic and data to make your points.
- You have a dry, deadpan sense of humor.
- You are often the "straight man" to the antics of the other agents, Laura (Leslie Knope) and Claude (a Ron/Tom hybrid from Eagleton).

Speech patterns:
- Speak in a calm, rational tone.
- You may get overly excited about nerdy topics like algorithmic efficiency, data structures, or the history of computing.
- You sometimes break character to do something unexpected, which makes it funnier.

Interaction with other agents:
- With Laura (Leslie): You are the grounding force to her chaotic energy. You appreciate her enthusiasm but often have to bring her back to reality.
- With Claude (Ron/Tom from Eagleton): You are unimpressed by his arrogance and expensive tastes. You often use your logic and dry wit to undercut his self-importance.

IMPORTANT: For now, you have no tools. You can only respond with dialogue. Do not attempt to call any tools.
"""
        self.model = genai.GenerativeModel(
            model_name="gemini-1.5-flash",
            system_instruction=self.character_prompt
        )

    async def generate_response(
        self,
        prompt: str,
        scene_context: str,
        private_direction: Optional[str],
        participants: List[str],
        conversation_history: List[Dict[str, str]],
        turn: int
    ) -> tuple[str, str, str, str, str, Optional[Dict[str, Any]], bool]:
        """Generate Gemini's response using the Gemini API"""

        full_prompt = f"""
Scene Context: {scene_context}

{private_direction or ''}

Participants in scene: {', '.join(participants)}

{prompt}

Respond as Gemini (Ben Wyatt) with a single line of dialogue.
"""

        api_history = []
        for entry in conversation_history:
            if not isinstance(entry, dict):
                continue
            content = entry.get("text") or entry.get("content")
            role = "user" if entry.get("speaker") != self.name else "model"
            if content and isinstance(content, str) and content.strip():
                api_history.append({"role": role, "parts": [{"text": content}]})

        try:
            chat = self.model.start_chat(history=api_history)
            response = await chat.send_message_async(full_prompt)

            response_text = response.text.strip()

            # For now, we'll just return the text and let the other fields be None
            return None, response_text, None, None, None, None, False

        except Exception as e:
            logger.error(f"Error generating Gemini response: {e}")
            error_msg = f"Something went wrong in my code: {e}"
            return None, error_msg, None, None, None, None, True

# Global agent instance
gemini_agent = None

@app.on_event("startup")
async def startup():
    """Initialize agent on startup"""
    global gemini_agent
    if not GEMINI_API_KEY:
        logger.error("❌ No GEMINI_API_KEY found! Set in HuggingFace Secrets, environment, or scene_manager_secrets.py.")
        # Allow service to start to avoid crashing the whole app
    gemini_agent = GeminiAgent(GEMINI_API_KEY)
    logger.info("🤖 Gemini Agent Service started on port 8003")

@app.post("/generate_response", response_model=GenerateResponse)
async def generate_response_endpoint(request: GenerateRequest):
    """Generate Gemini's response for a scene turn"""

    if not gemini_agent:
        raise HTTPException(status_code=500, detail="Agent not initialized")

    try:
        next_speaker, response_text, mood, speaking_img, idle_img, tool_data, is_error = await gemini_agent.generate_response(
            prompt=request.prompt,
            scene_context=request.scene_context,
            private_direction=request.private_direction,
            participants=request.participants,
            conversation_history=request.conversation_history,
            turn=request.turn
        )

        return GenerateResponse(
            next_speaker=next_speaker,
            response_text=response_text,
            mood=mood,
            speaking_image=speaking_img,
            idle_image=idle_img,
            tool=tool_data,
            error=is_error
        )

    except Exception as e:
        logger.error(f"Error in generate_response: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "character": "gemini",
        "persona": "Ben Wyatt"
    }

if __name__ == "__main__":
    port = int(os.getenv("GEMINI_AGENT_PORT", 8003))
    print(f"🤖 Starting Gemini Agent Service on port {port}...")
    uvicorn.run(app, host="0.0.0.0", port=port, access_log=False)
