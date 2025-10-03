#!/usr/bin/env python3
"""
HuggingFace Spaces entry point for Scene Manager
Starts all services and keeps container alive
"""
import subprocess
import sys
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)

if __name__ == "__main__":
    # Define all services to start
    services = [
        ("Scene Server", ["python", "scene_server.py"]),
        ("Gameboy Hub", ["python", "gameboy_hub.py"]),
        ("Claude Agent", ["python", "agents/claude_agent.py"]),
        ("Laura Agent", ["python", "agents/laura_agent.py"])
    ]

    processes = []

    # Start all services
    for name, cmd in services:
        logger.info(f"Starting {name}...")
        try:
            p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            processes.append((name, p))
            logger.info(f"✅ {name} started (PID: {p.pid})")
        except Exception as e:
            logger.error(f"❌ Failed to start {name}: {e}")
            sys.exit(1)

    logger.info("All services started. Container running...")

    # Wait for all processes (keeps container alive)
    try:
        for name, p in processes:
            p.wait()
    except KeyboardInterrupt:
        logger.info("Shutting down all services...")
        for name, p in processes:
            p.terminate()
