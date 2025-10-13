#!/usr/bin/env python3
"""
Scene Director Agent - The ACTUAL brain of scene orchestration
Makes all decisions about who speaks, what they should say, and how the scene progresses
"""

import logging
import json
import os
from typing import Dict, List, Any, Optional, Tuple

try:
    from scene_manager_secrets import DIRECTOR_API_KEY
except ImportError:
    DIRECTOR_API_KEY = os.getenv("DIRECTOR_API_KEY") or os.getenv("ANTHROPIC_API_KEY")

logger = logging.getLogger(__name__)


class DirectorAgent:
    """
    The Director is the puppet master - it sees everything and controls everything
    It decides who speaks, what emotional tone they take, and guides the narrative
    """

    def __init__(self, model: str = "claude-sonnet-4-5"):
        """
        Initialize the Director with its own LLM connection

        Args:
            model: Model to use for directorial decisions
        """
        self.api_key = DIRECTOR_API_KEY
        self.model = model

        # Scene state tracking
        self.participant_stats = {}  # Track who's spoken how much

        # Scene configuration
        self.topic = ""
        self.participants = []
        self.scene_objective = ""  # Simple one-sentence goal

        logger.info("🎬 Scene Director Agent initialized - ready to orchestrate")

    async def initialize_scene(self,
                              topic: str,
                              participants: List[str],
                              intensity: str = "medium") -> Dict[str, Any]:
        """
        Analyze the scene request and create a dramatic plan

        This is where the Director decides the overall arc and strategy

        Args:
            topic: What the scene is about
            participants: Who's in the scene
            intensity: How heated it should get (low/medium/high)

        Returns:
            Scene plan with arc, character motivations, and first speaker
        """
        self.topic = topic
        self.participants = participants
        self.participant_stats = {p: {"turns": 0, "words": 0} for p in participants}

        # Import adapter for LLM calls
        from anthropic_adapter import AnthropicAdapter

        # Debug API key
        if not self.api_key:
            logger.error("🚨 Director has NO API KEY!")
            raise ValueError("Director API key is missing")
        else:
            logger.info(f"🔑 Director API key present: {self.api_key[:10]}...")

        adapter = AnthropicAdapter(api_key=self.api_key, model=self.model)

        # Director's analysis prompt - Scene setup and interpretation
        analysis_prompt = f"""You are a TV director setting up a quick comedic scene.

USER INPUT: {topic}
CHARACTERS: {', '.join(participants)}

Your job is to:
1. Determine if the input describes SCENE SETTING (physical environment, situation) or DIALOGUE DIRECTION (what characters should talk about)
2. Set the physical scene if needed
3. Create a scene objective

Interpret the input:
- If it describes a location/situation (e.g., "coffee shop debate about water"), extract that as the setting
- If it describes character behavior (e.g., "Claude is being pretentious"), use that for the objective
- If it's both, separate them appropriately

Output as JSON:
{{
    "setting": "Physical location and situation (e.g., 'at their desk setup' or 'coffee shop, waiting for orders')",
    "scene_objective": "What should happen in this scene (e.g., 'Laura calls out Claude's pretentious attitude about AI')",
    "first_speaker": "{', '.join(participants)}"
}}"""

        try:
            response = await adapter.generate_response(
                messages=[{"role": "user", "content": analysis_prompt}],
                system_prompt="You are a director who outputs only valid JSON. Never wrap JSON in markdown code blocks. Return raw JSON only.",
                max_tokens=1024,
                temperature=0.8
            )

            # Debug the raw response
            raw_content = response.get("content", "")
            stop_reason = response.get("stop_reason", "unknown")
            logger.info(f"🔍 DEBUG Director raw response (first 500 chars): {raw_content[:500]}")
            logger.info(f"🔍 DEBUG Response type: {type(raw_content)}, Length: {len(raw_content)}")
            logger.info(f"🔍 DEBUG Stop reason: {stop_reason}")

            if not raw_content:
                logger.error("Director received empty response from API")
                raise ValueError("Empty response from API")

            # Strip markdown code blocks if present
            if raw_content.strip().startswith("```"):
                # Remove ```json or ``` from start and ``` from end
                raw_content = raw_content.strip()
                if raw_content.startswith("```json"):
                    raw_content = raw_content[7:]  # Remove ```json
                elif raw_content.startswith("```"):
                    raw_content = raw_content[3:]  # Remove ```
                if raw_content.endswith("```"):
                    raw_content = raw_content[:-3]  # Remove trailing ```
                raw_content = raw_content.strip()

            # Try to parse JSON, with fallback for incomplete responses
            try:
                scene_plan = json.loads(raw_content if raw_content else "{}")
            except json.JSONDecodeError as json_err:
                logger.warning(f"⚠️ JSON parse error: {json_err}")
                logger.warning(f"⚠️ Raw content: {raw_content}")
                logger.warning(f"⚠️ Using fallback scene plan")

                # Fallback: Create valid plan from topic
                scene_plan = {
                    "setting": "their usual location",
                    "scene_objective": f"A conversation about {topic}",
                    "first_speaker": participants[0]
                }

            # Store scene information
            self.scene_objective = scene_plan.get("scene_objective", f"A conversation about {topic}")
            self.setting = scene_plan.get("setting", "their usual location")

            logger.info(f"🎬 Director's scene setting: {self.setting}")
            logger.info(f"🎬 Director's objective: {self.scene_objective}")

            return scene_plan

        except Exception as e:
            logger.error(f"🚨 FATAL: Director failed to create scene plan: {e}")
            raise Exception(f"Cannot start scene - Director initialization failed: {e}")

    async def handle_scene_continuation(self,
                                       old_topic: str,
                                       new_topic: str,
                                       unseen_conversation: List[Dict[str, str]],
                                       participants: List[str],
                                       next_speaker: str) -> Dict[str, Any]:
        """
        Guide scene transition when direction changes mid-scene

        Analyzes conversation so far and provides explicit guidance for pivoting
        to the new direction while maintaining character consistency.

        Args:
            old_topic: Original scene direction
            new_topic: New scene direction from user
            unseen_conversation: All conversation turns since last Director involvement
            participants: List of character names
            next_speaker: Who speaks next (for targeted guidance)

        Returns:
            {
                "next_speaker_guidance": str,  # Explicit instruction for next speaker
                "updated_objective": str        # New scene objective
            }
        """
        from anthropic_adapter import AnthropicAdapter

        if not self.api_key:
            logger.error("🚨 Director has NO API KEY for scene continuation!")
            raise ValueError("Director API key is missing")

        adapter = AnthropicAdapter(api_key=self.api_key, model=self.model)

        # Format conversation history for Director
        conversation_text = "\n".join([
            f"{msg.get('role', 'unknown').upper()}: {msg.get('content', '')}"
            for msg in unseen_conversation
        ])

        # Director's transition prompt
        transition_prompt = f"""You are a TV director managing a comedic scene between {' and '.join(participants)}.

ORIGINAL DIRECTION: {old_topic}

CONVERSATION SO FAR:
{conversation_text}

NEW DIRECTION FROM USER: {new_topic}

Your job: Provide explicit guidance for {next_speaker} to pivot the conversation toward the new direction.

Analyze the current tone and topic, then craft a ONE-SENTENCE instruction that:
1. Acknowledges where the conversation is now
2. Tells {next_speaker} specifically how to shift toward the new direction
3. Maintains their character voice/personality

Format your response as JSON:
{{
    "next_speaker_guidance": "Direct instruction to {next_speaker} (e.g., 'Pivot to Zelda games while maintaining your aristocratic tone. Make dad jokes about Link and Ganon.')",
    "updated_objective": "One-sentence scene objective based on new direction"
}}"""

        try:
            response = await adapter.generate_response(
                messages=[{"role": "user", "content": transition_prompt}],
                system_prompt="You are a director who outputs only valid JSON. Never wrap JSON in markdown code blocks. Return raw JSON only.",
                max_tokens=512,
                temperature=0.7
            )

            raw_content = response.get("content", "")
            logger.info(f"🔄 Director transition response: {raw_content[:200]}...")

            # Strip markdown code blocks if present
            if raw_content.strip().startswith("```"):
                raw_content = raw_content.strip()
                if raw_content.startswith("```json"):
                    raw_content = raw_content[7:]
                elif raw_content.startswith("```"):
                    raw_content = raw_content[3:]
                if raw_content.endswith("```"):
                    raw_content = raw_content[:-3]
                raw_content = raw_content.strip()

            # Parse JSON
            try:
                transition_plan = json.loads(raw_content if raw_content else "{}")
            except json.JSONDecodeError as json_err:
                logger.warning(f"⚠️ JSON parse error in transition: {json_err}")
                logger.warning(f"⚠️ Using fallback transition plan")

                # Fallback: Simple transition
                transition_plan = {
                    "next_speaker_guidance": f"Shift the conversation toward: {new_topic}",
                    "updated_objective": new_topic
                }

            logger.info(f"🎬 Director guidance for {next_speaker}: {transition_plan.get('next_speaker_guidance')}")
            logger.info(f"🎬 Updated objective: {transition_plan.get('updated_objective')}")

            return transition_plan

        except Exception as e:
            logger.error(f"🚨 Director transition failed: {e}")
            # Fallback: Basic transition without Director
            return {
                "next_speaker_guidance": f"Continue the conversation, but shift focus to: {new_topic}",
                "updated_objective": new_topic
            }

