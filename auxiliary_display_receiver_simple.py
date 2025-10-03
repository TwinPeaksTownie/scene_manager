#!/usr/bin/env python3
"""
Simple Auxiliary Display Receiver for Scene Manager
Connects to gameboy_hub and displays images on TFT screen
"""

import asyncio
import json
import logging
import websockets
import pygame
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Configuration
HUB_URL = 'ws://174.165.47.128:1025/ws'
DEVICE_NAME = 'auxiliary_display'
IMAGE_DIR = '/home/user/rp_client/assets/images/tft_images'
TFT_SIZE = (240, 240)

class SimpleAuxiliaryDisplay:
    """Simple display that shows specific images on TFT"""

    def __init__(self):
        self.websocket = None
        self.device_name = DEVICE_NAME
        self.image_dir = Path(IMAGE_DIR)

        # Check if we can write to framebuffer
        self.use_framebuffer = False
        fb_path = '/dev/fb0'
        if Path(fb_path).exists():
            try:
                # Test write access
                with open(fb_path, 'wb') as fb:
                    self.use_framebuffer = True
                logger.info(f"✅ TFT framebuffer detected and writable: {fb_path}")
            except PermissionError:
                logger.warning(f"⚠️ TFT framebuffer exists but not writable: {fb_path}")
            except Exception as e:
                logger.warning(f"⚠️ TFT framebuffer check failed: {e}")
        else:
            logger.info(f"ℹ️ No TFT framebuffer detected, using pygame window only")

        # Initialize pygame
        pygame.init()
        self.screen = pygame.display.set_mode(TFT_SIZE)
        pygame.display.set_caption("Auxiliary Display")
        logger.info(f"🖥️ Simple Auxiliary Display initialized (framebuffer: {self.use_framebuffer})")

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

        if msg_type == 'display_image':
            # Show specific image
            image_name = data.get('image')
            if image_name:
                logger.info(f"📺 Display image: {image_name}")
                await self.show_image(image_name)
        elif msg_type == 'conversation_reset':
            logger.info("🔄 Conversation reset")
            await self.clear_display()
        else:
            logger.debug(f"Ignoring message type: {msg_type}")

    async def show_image(self, image_name: str):
        """Load and display an image on the TFT"""
        try:
            image_path = self.image_dir / image_name
            if not image_path.exists():
                logger.error(f"Image not found: {image_path}")
                return

            # Load image
            image = pygame.image.load(str(image_path)).convert()

            # Scale to fit TFT (240x240)
            image = pygame.transform.scale(image, TFT_SIZE)

            # Display on pygame window
            self.screen.blit(image, (0, 0))
            pygame.display.flip()

            # Write to framebuffer if available
            if self.use_framebuffer:
                self._write_to_framebuffer(image)

            logger.info(f"✅ Displayed image: {image_name}")

        except Exception as e:
            logger.error(f"Error displaying image {image_name}: {e}", exc_info=True)

    def _write_to_framebuffer(self, surface):
        """Write pygame surface to TFT framebuffer as RGB565"""
        try:
            width, height = surface.get_size()

            with open('/dev/fb0', 'wb') as fb:
                for y in range(height):
                    for x in range(width):
                        # Get pixel as RGB
                        r, g, b, _ = surface.get_at((x, y))
                        # Convert to RGB565 (5-6-5 bits)
                        r565 = (r >> 3) & 0x1f
                        g565 = (g >> 2) & 0x3f
                        b565 = (b >> 3) & 0x1f
                        pixel565 = (r565 << 11) | (g565 << 5) | b565

                        # Write as little-endian 16-bit
                        fb.write(pixel565.to_bytes(2, 'little'))
        except Exception as e:
            logger.error(f"Error writing to framebuffer: {e}")

    async def clear_display(self):
        """Clear the display to black"""
        self.screen.fill((0, 0, 0))
        pygame.display.flip()

        if self.use_framebuffer:
            black_surface = pygame.Surface(TFT_SIZE)
            black_surface.fill((0, 0, 0))
            self._write_to_framebuffer(black_surface)

    async def start(self):
        """Start the receiver"""
        # Clear display initially
        await self.clear_display()

        # Connect to hub (will retry on disconnect)
        await self.connect_to_hub()

    def cleanup(self):
        """Clean up pygame resources"""
        pygame.quit()

async def main():
    display = SimpleAuxiliaryDisplay()
    try:
        await display.start()
    except KeyboardInterrupt:
        logger.info("Shutting down...")
    finally:
        display.cleanup()

if __name__ == "__main__":
    asyncio.run(main())
