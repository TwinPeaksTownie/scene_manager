#!/usr/bin/env python3
"""
Agent Library - Pure Python classes without FastAPI
For direct import into monolithic app.py
"""

import httpx
from typing import List, Dict, Any, Optional
from pydantic import BaseModel


class GenerateResponse(BaseModel):
    next_speaker: str
    response_text: str
    mood: Optional[str] = None
    speaking_image: Optional[str] = None
    idle_image: Optional[str] = None
    tool: Optional[Dict[str, Any]] = None
    error: Optional[bool] = None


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
    ) -> GenerateResponse:
        """Generate Claude's response using Anthropic API"""

        full_prompt = f"""{self.character_prompt}

Scene Context: {scene_context}

{private_direction or ''}

Participants in scene: {', '.join(participants)}

{prompt}

Respond as Claude with a single line of dialogue. Be witty, aristocratic, and slightly condescending. You communicate through TTS, so take a voice first approach for your responses.
DO NOT use asterisks or stage directions like *laughs* or *sighs*. Only spoken dialogue.
After your response, on a new line starting with "NEXT:", indicate who should speak next.
On another line starting with "MOOD:", indicate your current mood (neutral/helpful/snarky)."""

        try:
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

                lines = content.strip().split('\n')
                dialogue = lines[0]

                import re
                dialogue = re.sub(r'\*[^*]+\*', '', dialogue).strip()
                dialogue = dialogue.replace('*', '')

                next_speaker = "laura"
                mood = "neutral"

                for line in lines[1:]:
                    if line.startswith("NEXT:"):
                        next_speaker = line.replace("NEXT:", "").strip().lower()
                    elif line.startswith("MOOD:"):
                        mood = line.replace("MOOD:", "").strip().lower()

                return GenerateResponse(
                    next_speaker=next_speaker,
                    response_text=dialogue,
                    mood=mood,
                    speaking_image=None,
                    idle_image=None,
                    tool=None
                )

        except Exception as e:
            return GenerateResponse(
                next_speaker="laura",
                response_text=f"Error: {str(e)}",
                mood="error",
                error=True
            )


class LauraAgent:
    """Laura character agent - chaotic Best Buy employee AI"""

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.name = "laura"
        # Character prompt would go here - copying from laura_agent.py

    async def generate_response(
        self,
        prompt: str,
        scene_context: str,
        private_direction: Optional[str],
        participants: List[str],
        conversation_history: List[Dict[str, str]]
    ) -> GenerateResponse:
        """Generate Laura's response - placeholder for now"""
        return GenerateResponse(
            next_speaker="claude",
            response_text="I need my full character prompt copied here",
            mood="neutral"
        )
