#!/usr/bin/env python3
"""
BattleBots AI Theater - HuggingFace Spaces Entry Point
Starts all required services for the multi-agent conversation system
"""

import subprocess
import time
import sys
import os
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def start_service(name, command, port):
    """Start a service in the background"""
    logger.info(f"Starting {name} on port {port}...")

    # Explicitly pass environment variables (especially API keys from HuggingFace Secrets)
    env = os.environ.copy()

    process = subprocess.Popen(
        command,
        shell=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        env=env
    )

    # Give it a moment to fail if there's an import error
    time.sleep(1)

    # Check if process died immediately
    if process.poll() is not None:
        stdout, stderr = process.communicate()
        logger.error(f"❌ {name} failed to start!")
        logger.error(f"STDOUT: {stdout}")
        logger.error(f"STDERR: {stderr}")
        raise RuntimeError(f"{name} failed to start")

    logger.info(f"✅ {name} started (PID: {process.pid})")
    return process

def main():
    """Start all services required for the theater"""
    services = []

    try:
        # Clear old logs to prevent storage limit exceeded
        import glob
        for log_file in glob.glob("/tmp/*.log"):
            try:
                os.remove(log_file)
                logger.info(f"Removed old log: {log_file}")
            except:
                pass

        # Log API key presence for debugging
        claude_key = os.environ.get("CLAUDE_API_KEY")
        laura_key = os.environ.get("LAURA_API_KEY")
        logger.info(f"CLAUDE_API_KEY present: {bool(claude_key)}")
        logger.info(f"LAURA_API_KEY present: {bool(laura_key)}")

        # Start agent services first
        logger.info("🎭 Starting BattleBots AI Theater services...")

        # Set port environment variables for agents
        os.environ["CLAUDE_AGENT_PORT"] = "8001"
        os.environ["LAURA_AGENT_PORT"] = "8002"

        services.append(start_service(
            "Claude Agent",
            "python agents/claude_agent.py",
            8001
        ))

        services.append(start_service(
            "Laura Agent",
            "python agents/laura_agent.py",
            8002
        ))

        # Gameboy Hub has been merged into Scene Server (port 7860)
        # No longer starting as separate service

        # Start main scene server (this will be the primary service HuggingFace monitors)
        # Now includes WebSocket endpoint and dialogue distribution
        logger.info("Starting Scene Server on port 7860...")
        subprocess.run(["python", "scene_server.py"], check=True)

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
