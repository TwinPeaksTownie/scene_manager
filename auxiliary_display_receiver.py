#!/usr/bin/env python3
"""
Auxiliary Display Receiver - WebSocket client for secondary displays
Connects to gameboy_hub and updates DisplayManager based on commands
"""

import asyncio
import json
import logging
import sys
from pathlib import Path
import websockets

# Import DisplayManager from rp_client
sys.path.insert(0, '/home/user/rp_client/display')
from display_manager import DisplayManager

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Configuration
HUB_URL = 'ws://174.165.47.128:1025/ws'
DEVICE_NAME = 'auxiliary_display'
WINDOW_SIZE = 240  # Size for 1.3" TFT display

class AuxiliaryDisplayReceiver:
    """Receives display commands from hub and updates DisplayManager"""

    def __init__(self):
        self.display_manager = None
        self.websocket = None
        self.device_name = DEVICE_NAME

        logger.info(f"🖥️ Auxiliary Display Receiver initialized")

    async def connect_to_hub(self):
        """Connect to gameboy_hub via WebSocket"""
        while True:
            try:
                async with websockets.connect(HUB_URL) as websocket:
                    self.websocket = websocket
                    logger.info(f"🔗 Connected to Hub at {HUB_URL}")

                    # Register as auxiliary display device
                    await websocket.send(json.dumps({
                        "type": "device_registration",
                        "speaker": self.device_name
                    }))
                    logger.info(f"📝 Registered as {self.device_name}")

                    # Listen for commands
                    async for message in websocket:
                        try:
                            data = json.loads(message)
                            await self.handle_command(data)
                        except json.JSONDecodeError as e:
                            logger.error(f"Invalid JSON received: {e}")
                        except Exception as e:
                            logger.error(f"Error handling message: {e}", exc_info=True)

            except (websockets.exceptions.ConnectionClosedError,
                    websockets.exceptions.ConnectionClosedOK,
                    ConnectionRefusedError) as e:
                logger.error(f"WebSocket connection error: {e}")
                self.websocket = None
                logger.info("Retrying connection in 5 seconds...")
                await asyncio.sleep(5)
            except Exception as e:
                logger.error(f"Unexpected error: {e}", exc_info=True)
                await asyncio.sleep(5)

    async def handle_command(self, data: dict):
        """Handle incoming display commands"""
        msg_type = data.get('type')

        if msg_type == 'display_update':
            # Update display state and mood
            state = data.get('state', 'idle')
            mood = data.get('mood')
            text = data.get('text')

            logger.info(f"📺 Display update: state={state}, mood={mood}")

            if self.display_manager:
                await self.display_manager.update_display(
                    state=state,
                    mood=mood,
                    text=text
                )

        elif msg_type == 'display_image':
            # Show specific image (if we want to send custom images later)
            image_path = data.get('image_path')
            logger.info(f"🖼️ Display image: {image_path}")
            # TODO: Implement custom image loading if needed

        elif msg_type == 'conversation_reset':
            logger.info("🔄 Conversation reset - returning to idle")
            if self.display_manager:
                await self.display_manager.update_display(state='idle')

        else:
            logger.warning(f"Unknown message type: {msg_type}")

    async def start(self):
        """Start the receiver"""
        # Initialize DisplayManager
        logger.info("Initializing DisplayManager...")
        self.display_manager = DisplayManager(window_size=WINDOW_SIZE)

        # Start background rotation task
        asyncio.create_task(self.display_manager.rotate_background())

        # Connect to hub (will retry on disconnect)
        await self.connect_to_hub()

async def main():
    receiver = AuxiliaryDisplayReceiver()
    try:
        await receiver.start()
    except KeyboardInterrupt:
        logger.info("Shutting down...")
    finally:
        if receiver.display_manager:
            receiver.display_manager.cleanup()

if __name__ == "__main__":
    asyncio.run(main())
