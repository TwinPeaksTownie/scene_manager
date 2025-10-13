#!/usr/bin/env python3
"""
ElevenLabs TTS Service for Scene Manager
Generates audio files for dialogue
"""

import os
import httpx
import hashlib
from pathlib import Path

# Voice configuration
# Try to load from CTS config first
import sys
sys.path.insert(0, '/Users/lauras/Desktop/laura')
try:
    from CTS.config.secret import ELEVENLABS_API_KEY
except ImportError:
    ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY")

VOICE_IDS = {
    "laura": "qEwI395unGwWV1dn3Y65",
    "claude": "uY96J30mUhYUIymmD5cu"  # alfred voice
}

# Use /tmp for audio caching (HuggingFace has read-only /app filesystem)
AUDIO_DIR = Path("/tmp/audio")
AUDIO_DIR.mkdir(parents=True, exist_ok=True)


async def generate_tts(text: str, speaker: str) -> str:
    """
    Generate TTS audio using ElevenLabs

    Args:
        text: Text to speak
        speaker: "claude" or "laura"

    Returns:
        URL path to audio file (e.g., "/static/audio/abc123.mp3")
    """
    # Get voice ID
    voice_id = VOICE_IDS.get(speaker)
    if not voice_id:
        raise ValueError(f"Unknown speaker: {speaker}")

    # Create filename from hash of text + speaker
    content_hash = hashlib.md5(f"{speaker}:{text}".encode()).hexdigest()
    filename = f"{content_hash}.mp3"
    filepath = AUDIO_DIR / filename

    # Return existing file if already generated
    if filepath.exists():
        return f"/tmp/audio/{filename}"

    # Generate audio with ElevenLabs
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"

    headers = {
        "xi-api-key": ELEVENLABS_API_KEY,
        "Content-Type": "application/json"
    }

    payload = {
        "text": text,
        "model_id": "eleven_flash_v2_5",
        "voice_settings": {
            "stability": 0.5,
            "similarity_boost": 0.75
        }
    }

    async with httpx.AsyncClient() as client:
        response = await client.post(url, json=payload, headers=headers, timeout=30.0)
        response.raise_for_status()

        # Save audio file
        with open(filepath, 'wb') as f:
            f.write(response.content)

    return f"/tmp/audio/{filename}"
