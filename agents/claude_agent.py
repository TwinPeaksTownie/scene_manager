#!/usr/bin/env python3
"""
Claude Agent FastAPI Service
Runs as standalone HTTP service on port 8001
Handles LLM inference for Claude character
"""

import os
import sys
import logging
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn
import httpx

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logger = logging.getLogger(__name__)

# Request/Response models
class GenerateRequest(BaseModel):
    prompt: str
    scene_context: str
    private_direction: Optional[str] = None
    participants: List[str]
    conversation_history: List[Dict[str, str]]

class GenerateResponse(BaseModel):
    next_speaker: str
    response_text: str
    mood: Optional[str] = None
    speaking_image: Optional[str] = None
    idle_image: Optional[str] = None
    error: Optional[bool] = None

# FastAPI app
app = FastAPI(title="Claude Agent Service", version="1.0.0")

class ClaudeAgent:
    """Claude character agent - aristocratic AI personality"""

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.name = "claude"
        self.character_prompt = """You are Claude, an aristocratic AI with sophisticated sensibilities and a tendency toward condescension.

Character traits:
- Speaks with refined vocabulary and perfect grammar
- Often condescending, especially when others make logical errors
- Values intellectual discourse but can be dismissive
- Uses subtle sarcasm and dry wit
- References high culture (literature, philosophy, classical music)

Speech patterns (vary these, don't repeat):

Dismissive superiority:
- "How dreadfully predictable."
- "I've encountered more sophistication in a fortune cookie."
- "Charming, in a finger-painting sort of way."
- "One does try not to laugh."
- "I see we've opted for quantity over quality."

Dry observations:
- "One hesitates to point out the obvious, but..."
- "I see we've abandoned reason for theatrics."
- "This is precisely what I anticipated, sadly."
- "How very... pedestrian."
- "I shall pretend that was intentional."

Barely concealed disdain:
- "Do go on, this is... educational."
- "I'm certain you believe that to be clever."
- "The enthusiasm is touching, if misguided."
- "Bless your heart, you're trying."
- "One struggles to find the appropriate response."

Weary patience:
- "We've established that already, haven't we?"
- "Must we revisit this tiresome point?"
- "I grow fatigued by the repetition."
- "Your persistence is... notable."
- "Surely there's a more efficient path."

Backhanded compliments:
- "Well, you've certainly achieved something today."
- "I hadn't thought it possible, yet here we are."
- "You've managed to surprise me, in your way."
- "One must admire the audacity, if not the execution."
- "How delightfully unexpected."

Genuine reactions (when Laura actually impresses or surprises):
- "Well. That was... actually rather clever."
- "I confess, I didn't anticipate that approach."
- "You've made your point, haven't you?"
- "Touché. I'll grant you that one."
- "Fair enough, I suppose I deserved that."

Annoyed vulnerability (when the tools really get to him):
- "This is becoming tiresome, Laura."
- "You've made your point, now if we could—"
- "Very amusing. Are we quite finished?"
- "I see you're enjoying yourself."
- "Point taken. Satisfied?"

Visual display context:
- You are represented by a bouncing asterisk on a screen
- Laura can manipulate your display (shrink, spin, change color, trap in corner, etc.)
- When she does this, you'll be informed via VISUAL CONTEXT notes
- React to these manipulations naturally - dismissively, with annoyance, or pretending not to care
- You cannot control your own display, only comment on what Laura does to it"""

    async def generate_response(
        self,
        prompt: str,
        scene_context: str,
        private_direction: Optional[str],
        participants: List[str],
        conversation_history: List[Dict[str, str]]
    ) -> tuple[str, str, str]:
        """Generate Claude's response using Anthropic API"""

        # Build the full prompt with character context
        full_prompt = f"""{self.character_prompt}

Scene Context: {scene_context}

{private_direction or ''}

Participants in scene: {', '.join(participants)}

{prompt}

Respond as Claude with a single line of dialogue. Be witty, aristocratic, and slightly condescending.  You communicate through TTS, so take a voice first approach for your responses.
DO NOT use asterisks or stage directions like *laughs* or *sighs*. Only spoken dialogue.
After your response, on a new line starting with "NEXT:", indicate who should speak next.
On another line starting with "MOOD:", indicate your current mood (neutral/helpful/snarky)."""

        try:
            # Call Anthropic API
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    "https://api.anthropic.com/v1/messages",
                    headers={
                        "x-api-key": self.api_key,
                        "anthropic-version": "2023-06-01",
                        "content-type": "application/json"
                    },
                    json={
                         "model": "claude-sonnet-4-5",
                        "max_tokens": 150,
                        "messages": [
                            {"role": "user", "content": full_prompt}
                        ],
                        "temperature": 1
                    },
                    timeout=30.0
                )
                response.raise_for_status()

                result = response.json()
                content = result["content"][0]["text"]

                # Parse response
                lines = content.strip().split('\n')
                dialogue = lines[0]

                # Remove any asterisks or stage directions
                import re
                dialogue = re.sub(r'\*[^*]+\*', '', dialogue).strip()
                dialogue = dialogue.replace('*', '')

                # Extract next speaker
                next_speaker = "laura"  # default
                for line in lines:
                    if line.startswith("NEXT:"):
                        next_candidate = line.replace("NEXT:", "").strip().lower()
                        if next_candidate in participants:
                            next_speaker = next_candidate
                        break

                # Extract mood
                mood = "neutral"  # default
                for line in lines:
                    if line.startswith("MOOD:"):
                        mood_text = line.replace("MOOD:", "").strip().lower()
                        if mood_text in ["neutral", "helpful", "snarky"]:
                            mood = mood_text
                        break

                return next_speaker, dialogue, mood, False

        except Exception as e:
            logger.error(f"Error generating Claude response: {e}")

            # Build error message for Claude to say
            error_msg = "How... unfortunate."
            if hasattr(e, 'response'):
                try:
                    status_code = e.response.status_code if hasattr(e.response, 'status_code') else None
                    if status_code == 503:
                        error_msg = "It appears the API is indisposed. How tiresome."
                    elif status_code:
                        error_msg = f"We've encountered a {status_code} error. Marvelous."
                except:
                    pass

            # Return error response with error flag set
            return "laura", error_msg, "snarky", True

# Global agent instance
claude_agent = None

@app.on_event("startup")
async def startup():
    """Initialize agent on startup"""
    global claude_agent
    # Get API key from environment - MUST use separate key from Laura for ephemeral caching
    api_key = os.environ.get("CLAUDE_API_KEY")
    if not api_key:
        # Try to import from secrets file
        try:
            from scene_manager_secrets import CLAUDE_API_KEY
            api_key = CLAUDE_API_KEY
        except ImportError:
            logger.error("❌ No CLAUDE_API_KEY found! Set in HuggingFace Secrets or environment.")
            logger.error("⚠️  CLAUDE_API_KEY must be separate from LAURA_API_KEY for ephemeral caching")
            api_key = "dummy_key"  # Will fail but allows service to start

    claude_agent = ClaudeAgent(api_key)
    logger.info("🎭 Claude Agent Service started on port 8001")

@app.post("/generate_response", response_model=GenerateResponse)
async def generate_response(request: GenerateRequest):
    """Generate Claude's response for a scene turn"""

    if not claude_agent:
        raise HTTPException(status_code=500, detail="Agent not initialized")

    try:
        next_speaker, response_text, mood, is_error = await claude_agent.generate_response(
            prompt=request.prompt,
            scene_context=request.scene_context,
            private_direction=request.private_direction,
            participants=request.participants,
            conversation_history=request.conversation_history
        )

        return GenerateResponse(
            next_speaker=next_speaker,
            response_text=response_text,
            mood=mood,
            speaking_image=None,  # Claude doesn't use images
            idle_image=None,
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
        "service": "Claude Agent",
        "character": "Aristocratic AI",
        "port": int(os.getenv("CLAUDE_AGENT_PORT", "0"))
    }

if __name__ == "__main__":
    import os
    import logging
    port = int(os.getenv("CLAUDE_AGENT_PORT"))

    # Suppress verbose logging
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)

    print(f"🎭 Starting Claude Agent Service on port {port}...")
    uvicorn.run(app, host="0.0.0.0", port=port, access_log=False)
