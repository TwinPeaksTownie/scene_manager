#!/bin/bash
# BattleBots Demo Launcher (No Password Required)
# Starts all services in background with logs

cd "$(dirname "$0")"

# Activate virtual environment
source /Users/lauras/Desktop/laura/venv/bin/activate

# Kill any existing services
pkill -f "scene_server.py"
pkill -f "gameboy_hub.py"
pkill -f "claude_agent.py"
pkill -f "laura_agent.py"

sleep 1

# Start services in background with output to terminal
echo "🎬 Starting Scene Server..."
python3 scene_server.py &

sleep 2

echo "🎮 Starting Gameboy Hub..."
python3 gameboy_hub.py &

sleep 1

echo "🎭 Starting Claude Agent..."
python3 agents/claude_agent.py &

sleep 1

echo "🎭 Starting Laura Agent..."
python3 agents/laura_agent.py &

sleep 2

echo ""
echo "✅ All services started!"
echo "Scene Server: http://localhost:8787"
echo "Gameboy Hub: http://localhost:1025"
echo "Claude Agent: http://localhost:8001"
echo "Laura Agent: http://localhost:8002"
echo ""
echo "Press Ctrl+C to stop all services"

# Wait for user interrupt
wait
