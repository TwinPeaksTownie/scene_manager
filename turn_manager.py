#!/usr/bin/env python3
"""
Clean Turn Manager - Pure Orchestration
Only manages turn flow, agents handle their own context
"""

import asyncio
import logging
import os
import time
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
import httpx

from director_agent import DirectorAgent

logger = logging.getLogger(__name__) 

@dataclass
class DialogueExchange:
    """Single turn of dialogue"""
    turn_number: int
    speaker: str
    text: str
    next_speaker: str
    generated_at: float
    distributed_at: Optional[float] = None
    # Visual data for display
    mood: Optional[str] = None
    speaking_image: Optional[str] = None
    idle_image: Optional[str] = None
    # Tool data for Laura's display manipulation
    tool: Optional[Dict[str, Any]] = None

class TurnManager:
    """
    Clean turn orchestrator - ONLY manages turn flow
    Does not manage context, build prompts, or make decisions
    """

    def __init__(self,
                 director_api_key: str,
                 agent_service_urls: Dict[str, str], # NEW: Dictionary of agent_name -> service_url
                 max_turns: int = 8,
                 session_id: Optional[str] = None):
        """
        Initialize turn manager

        Args:
            director_api_key: API key for Director
            agent_service_urls: Dict of agent_name -> agent_service_url
            max_turns: Maximum turns in scene
            session_id: Session ID for multi-user support
        """
        # Director sets up scenes (gets API key from scene_manager_secrets)
        self.director = DirectorAgent()

        # Agent services for LLM inference
        self.agent_service_urls = agent_service_urls

        # Session management
        self.session_id = session_id

        # Scene configuration
        self.max_turns = max_turns
        self.topic = ""
        self.original_topic = ""  # Track original topic for comparison on continue
        self.participants = list(agent_service_urls.keys()) # Participants are now derived from agent_service_urls

        # Scene state
        self.exchanges: Dict[int, DialogueExchange] = {}
        self.conversation_history: List[Dict[str, str]] = []
        self.scene_active = False
        self.stop_event = asyncio.Event()

        # Track what we're waiting for
        self.last_completed_turn = 0
        self.last_distributed_turn = 0
        self.last_director_turn = 0  # Track when Director was last involved (for cumulative reading)

        # Director's scene decisions
        self.first_speaker = None
        self.scene_objective = None
        self._pending_director_guidance: Optional[str] = None  # Temporary storage for Director guidance

        logger.info(f"🎬 Clean Turn Manager initialized with agent services: {list(agent_service_urls.keys())}")

    async def run_scene(
                       self,
                       topic: str,
                       participants: Optional[List[str]] = None, # This will be ignored, participants from agent_service_urls
                       intensity: str = "medium") -> bool:
        """
        Run a scene with clean orchestration

        Args:
            topic: What to argue about
            participants: Who's in it (will be derived from agent_service_urls)
            intensity: How heated

        Returns:
            Success boolean
        """
        try:
            self.scene_active = True
            self.topic = topic
            self.original_topic = topic  # Store original for comparison on continue
            # Ensure participants are consistent with agent_service_urls
            if participants and set(participants) != set(self.agent_service_urls.keys()):
                logger.warning(f"Participants {participants} provided to run_scene do not match initialized agents {list(self.agent_service_urls.keys())}. Using initialized agents.")
            self.participants = list(self.agent_service_urls.keys())
            self.stop_event.clear()

            logger.info("="*50)
            logger.info("🎬 STARTING CLEAN SCENE")
            logger.info(f"📝 Topic: {topic}")
            logger.info(f"🎭 Participants: {self.participants}")
            logger.info(f"🔥 Intensity: {intensity}")
            logger.info("="*50)

            # Step 1: Director sets up scene
            logger.info("🎬 Director planning scene...")
            scene_plan = await self.director.initialize_scene(
                topic=topic,
                participants=self.participants,
                intensity=intensity
            )

            # Store Director's decisions
            self.first_speaker = scene_plan.get('first_speaker', self.participants[0])
            self.scene_objective = scene_plan.get('scene_objective', topic)

            logger.info(f"📋 Scene Plan:")
            logger.info(f"   First Speaker: {self.first_speaker}")
            logger.info(f"   Objective: {self.scene_objective}")

            # Step 2: Start generation cascade with Turn 1
            # Turn 1 generation will automatically trigger Turn 2, which triggers Turn 3, etc.
            logger.info("🎬 Starting generation cascade with Turn 1...")

            # Generate Turn 1 (this will cascade to all subsequent turns)
            turn1_exchange = await self._generate_turn(1)

            # Distribute ONLY Turn 1 with is_first=True (plays immediately)
            # Turn 2+ will be distributed by N+2 buffering after playback_complete signals
            await self._distribute_turn(turn1_exchange, is_first=True)

            logger.info("✅ Scene started - Turn 1 distributed, cascade running, N+2 buffering active")

            # Wait for scene to complete
            await self.stop_event.wait()

            logger.info("🏁 Scene complete!")
            return True

        except Exception as e:
            logger.error(f"Scene failed: {e}", exc_info=True)
            return False
        finally:
            self.scene_active = False

    async def _generate_turn(self, turn: int) -> DialogueExchange:
        """
        Generate a single turn of dialogue by requesting text from the agent service.
        CRITICAL: Immediately triggers generation of Turn N+1 when Turn N text completes.

        Args:
            turn: Turn number

        Returns:
            DialogueExchange ready for distribution
        """
        # Determine speaker
        if turn == 1:
            # Director's choice for first speaker
            speaker = self.first_speaker
        else:
            # Alternate between participants
            if self.exchanges and (turn - 1) in self.exchanges:
                last_speaker = self.exchanges[turn - 1].speaker
                others = [p for p in self.participants if p != last_speaker]
                speaker = others[0] if others else self.participants[0]
            else:
                speaker = self.participants[0]

        logger.info(f"\n--- TURN {turn}: {speaker} ---")

        # Get agent service URL
        agent_url = self.agent_service_urls.get(speaker)
        if not agent_url:
            logger.error(f"Agent service URL for {speaker} not found")
            raise ValueError(f"Agent service URL for {speaker} not found")

        # Agent generates response via HTTP request
        try:
            # Check for pending Director guidance (from topic change)
            director_guidance = None
            if self._pending_director_guidance:
                director_guidance = self._pending_director_guidance
                self._pending_director_guidance = None  # Clear after using
                logger.info(f"🎬 Injecting Director guidance into turn {turn}")

            # Check if previous turn had a tool used (for visual context)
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
                    visual_context = f"VISUAL CONTEXT: Laura just {effect}. React naturally to this if it fits your character."

            # Combine Director guidance with visual context if both present
            private_direction = None
            if director_guidance and visual_context:
                private_direction = f"{director_guidance}\n\n{visual_context}"
            elif director_guidance:
                private_direction = director_guidance
            elif visual_context:
                private_direction = visual_context

            # Build prompt and context for the agent service
            prompt_payload = {
                "prompt": self._build_prompt(),
                "scene_context": f"Topic: {self.topic}\nObjective: {self.scene_objective}",
                "private_direction": private_direction,  # Now includes Director guidance when present
                "participants": self.participants,
                "conversation_history": self.conversation_history,
                "turn": turn  # Pass turn number for tool queueing
            }

            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{agent_url}/generate_response", # Assuming /generate_response endpoint
                    json=prompt_payload,
                    timeout=httpx.Timeout(30.0) # Increased timeout for LLM inference
                )
                response.raise_for_status() # Raise an exception for bad status codes

                agent_response = response.json()
                next_speaker = agent_response.get("next_speaker")
                response_text = agent_response.get("response_text")
                mood = agent_response.get("mood") # Assuming agent can return mood
                speaking_image = agent_response.get("speaking_image") # Assuming agent can return image
                idle_image = agent_response.get("idle_image") # Assuming agent can return image
                tool = agent_response.get("tool")  # Laura's tool data
                is_error = agent_response.get("error", False)  # Check for error flag

            # Check if this is an error response
            if is_error:
                logger.error(f"❌ Agent returned error response: {response_text}")
                logger.error(f"⛔ Stopping scene due to API error")
                self.scene_active = False
                self.stop_event.set()
                # Still distribute this error message so the character can TTS it
                # Then the scene will stop after this turn completes

            if tool:
                logger.info(f"✅ Generated with tool: {tool.get('action')} ({tool.get('timing')})")
            else:
                logger.info(f"✅ Generated: {response_text[:80]}...")

            # Create exchange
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

            # Store exchange and update history
            self.exchanges[turn] = exchange
            # Use proper Anthropic API format for conversation history
            self.conversation_history.append({
                "role": "assistant",
                "content": response_text
            })

            # CASCADE: Turn N text completes → immediately trigger Turn N+1 generation
            next_turn = turn + 1
            if next_turn <= self.max_turns and next_turn not in self.exchanges:
                logger.info(f"🔄 Text cascade: Turn {turn} complete → triggering Turn {next_turn} generation")
                asyncio.create_task(self._generate_turn(next_turn))

            return exchange

        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error generating turn {turn} from {speaker}: {e.response.status_code} - {e.response.text}")
            raise
        except Exception as e:
            logger.error(f"Failed to generate turn {turn} from {speaker}: {e}", exc_info=True)
            raise

    def _build_prompt(self) -> str:
        """
        Build minimal prompt for agent
        Agents handle their own character context
        """
        lines = []

        # Recent conversation for continuity
        if self.exchanges:
            lines.append("Recent conversation:")
            # Get last 6 turns from exchanges
            recent_turns = sorted([t for t in self.exchanges.keys()])[-6:]
            for turn_num in recent_turns:
                exchange = self.exchanges[turn_num]
                lines.append(f"{exchange.speaker.upper()}: {exchange.text}")
            lines.append("")

        # Add context about Laura's active tool effects
        # Check the most recent exchange for tool usage
        if self.exchanges:
            last_turn = max(self.exchanges.keys())
            last_exchange = self.exchanges[last_turn]
            if last_exchange.speaker == "laura" and last_exchange.tool:
                tool = last_exchange.tool
                action = tool.get("action")
                timing = tool.get("timing", "end")

                # Build context string based on action
                effect_descriptions = {
                    "shrink": "Laura shrunk your asterisk to 0.2x size",
                    "spin_out": "Laura made your asterisk spin wildly",
                    "drill": "Laura froze your asterisk and made it spin in place",
                    "corner_trap": "Laura trapped your asterisk in a corner",
                    "color": f"Laura changed your asterisk color to {tool.get('parameters', {}).get('color', 'a different color')}",
                    "opacity": f"Laura made your asterisk semi-transparent"
                }

                if action in effect_descriptions:
                    if timing == "start":
                        lines.append(f"VISUAL CONTEXT: {effect_descriptions[action]} while she was speaking.")
                    else:  # timing == "end"
                        lines.append(f"VISUAL CONTEXT: {effect_descriptions[action]} after she finished speaking.")
                    lines.append("")

        # Simple instruction
        lines.append("Generate your next line of dialogue.")
        lines.append("Keep it brief and in character.")

        return "\n".join(lines)

    async def _handle_topic_change(self, new_topic: str) -> str:
        """
        Handle scene direction change by engaging Director for transition guidance

        Args:
            new_topic: New scene direction from user

        Returns:
            Guidance string to inject into next turn's private_direction
        """
        # Get unseen conversation turns (since last Director involvement)
        unseen_turns = []
        for turn_num in sorted(self.exchanges.keys()):
            if turn_num > self.last_director_turn:
                exchange = self.exchanges[turn_num]
                unseen_turns.append({
                    "role": "assistant",  # All dialogue is assistant role in Anthropic format
                    "content": f"{exchange.speaker}: {exchange.text}"
                })

        logger.info(f"🔄 Topic change detected: '{self.topic}' → '{new_topic}'")
        logger.info(f"📚 Director will analyze {len(unseen_turns)} unseen turns (since turn {self.last_director_turn})")

        # Determine next speaker
        next_turn = self.last_completed_turn + 1
        if self.exchanges and self.last_completed_turn in self.exchanges:
            last_speaker = self.exchanges[self.last_completed_turn].speaker
            others = [p for p in self.participants if p != last_speaker]
            next_speaker = others[0] if others else self.participants[0]
        else:
            next_speaker = self.participants[0]

        # Call Director for transition guidance
        transition_plan = await self.director.handle_scene_continuation(
            old_topic=self.topic,
            new_topic=new_topic,
            unseen_conversation=unseen_turns,
            participants=self.participants,
            next_speaker=next_speaker
        )

        # Update scene state
        self.topic = new_topic
        self.scene_objective = transition_plan.get("updated_objective", new_topic)
        self.last_director_turn = self.last_completed_turn  # Mark this as last Director involvement

        guidance = transition_plan.get("next_speaker_guidance", f"Shift conversation to: {new_topic}")
        logger.info(f"✅ Director guidance ready for {next_speaker}: {guidance}")

        return guidance

    async def _distribute_turn(self, exchange: DialogueExchange, is_first: bool = False):
        """
        Send turn to devices for playback

        Args:
            exchange: Dialogue to distribute
            is_first: Whether this starts playback immediately
        """
        try:
            # Use HUB_PORT environment variable or default to 7860 (scene_server with merged hub)
            hub_port = os.getenv("HUB_PORT", "7860")
            hub_url = f"http://localhost:{hub_port}/api/dialogue/distribute_single"

            payload = {
                "speaker": exchange.speaker,
                "turn": exchange.turn_number,
                "text": exchange.text,
                "is_first": is_first,  # Only turn 1 gets True
            }

            # Add visual data if present
            if exchange.mood:
                payload["mood"] = exchange.mood
            if exchange.speaking_image:
                payload["speaking_image"] = exchange.speaking_image
            if exchange.idle_image:
                payload["idle_image"] = exchange.idle_image

            # Add tool data if present (from Laura)
            if exchange.tool:
                payload["tool"] = exchange.tool

            # Include session_id in cookies if available
            cookies = {}
            if self.session_id:
                cookies["session_id"] = self.session_id

            async with httpx.AsyncClient() as client:
                response = await client.post(
                    hub_url,
                    json=payload,
                    cookies=cookies,
                    timeout=httpx.Timeout(10.0)
                )

                if response.status_code == 200:
                    exchange.distributed_at = time.time()
                    self.last_distributed_turn = exchange.turn_number
                    logger.info(f"📤 Distributed turn {exchange.turn_number} (is_first={is_first})")
                else:
                    logger.error(f"Failed to distribute: {response.status_code}")

        except Exception as e:
            logger.error(f"Distribution error: {e}")

    async def handle_playback_complete(self, completed_turn: int):
        """
        Handle playback completion - ONLY distributes N+2 turn (generation already cascaded).

        playback_complete(N) → distribute Turn N+2 (which should already be generated by cascade)

        Args:
            completed_turn: Turn that just finished playing
        """
        self.last_completed_turn = max(self.last_completed_turn, completed_turn)
        logger.info(f"🔔 Turn {completed_turn} playback complete")

        # Distribute the next turn (should already be generated by cascade)
        next_turn_to_distribute = completed_turn + 1
        if next_turn_to_distribute <= self.max_turns:
            if next_turn_to_distribute in self.exchanges:
                exchange_to_distribute = self.exchanges[next_turn_to_distribute]
                if not exchange_to_distribute.distributed_at:
                    logger.info(f"📤 Distributing pre-generated turn {next_turn_to_distribute}")
                    await self._distribute_turn(exchange_to_distribute, is_first=False)
                else:
                    logger.info(f"⚠️ Turn {next_turn_to_distribute} already distributed")
            else:
                # Cascade should have generated this already - wait for it
                logger.warning(f"⏳ Turn {next_turn_to_distribute} not ready yet, waiting for cascade...")
                for _ in range(100):  # Wait up to 10 seconds
                    if next_turn_to_distribute in self.exchanges:
                        await self._distribute_turn(self.exchanges[next_turn_to_distribute], is_first=False)
                        logger.info(f"📤 Distributed turn {next_turn_to_distribute} after wait")
                        break
                    await asyncio.sleep(0.1)
                else:
                    logger.error(f"❌ Turn {next_turn_to_distribute} never generated by cascade")
        elif completed_turn == self.max_turns:
            logger.info(f"🏁 Final turn complete, ending scene")
            self.stop_event.set()

            # Notify frontend that scene is complete
            try:
                async with httpx.AsyncClient() as client:
                    await client.post(f"http://localhost:{self.hub_port}/api/scene/complete", timeout=2.0)
            except Exception as e:
                logger.error(f"Failed to notify scene completion: {e}")


    async def stop(self):
        """Stop the scene gracefully"""
        logger.info("🛑 Stopping scene...")
        self.scene_active = False
        self.stop_event.set()

        # No need to reset agents as they are external services

    def get_status(self) -> Dict[str, Any]:
        """Get current scene status"""
        return {
            "active": self.scene_active,
            "topic": self.topic,
            "participants": self.participants,
            "turns_completed": self.last_completed_turn,
            "turns_distributed": self.last_distributed_turn,
            "max_turns": self.max_turns
        }