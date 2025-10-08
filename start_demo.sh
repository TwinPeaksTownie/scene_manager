#!/bin/bash

# BattleBots AI Theater - Local Demo Launcher
# Starts all 4 services for testing the web interface

echo "🎭 Starting BattleBots AI Theater Demo..."
echo ""

# Set working directory
cd "$(dirname "$0")"

# Activate virtual environment
if [ -f "../../venv/bin/activate" ]; then
    source ../../venv/bin/activate
    echo "✅ Virtual environment activated"
else
    echo "⚠️  Virtual environment not found at ../../venv/bin/activate"
    echo "   Using system Python..."
fi

# Export port configuration for local testing
export PORT=7860
export HUB_PORT=7861
export CLAUDE_AGENT_PORT=7862
export LAURA_AGENT_PORT=7863

echo ""
echo "🚀 Starting services..."
echo "   Scene Server:  http://localhost:7860"
echo "   Gameboy Hub:   ws://localhost:7861"
echo "   Claude Agent:  http://localhost:7862"
echo "   Laura Agent:   http://localhost:7863"
echo ""

# Kill any existing processes on these ports
lsof -ti:7860 | xargs kill -9 2>/dev/null
lsof -ti:7861 | xargs kill -9 2>/dev/null
lsof -ti:7862 | xargs kill -9 2>/dev/null
lsof -ti:7863 | xargs kill -9 2>/dev/null

# Start services in background
python scene_server.py > logs/scene_server.log 2>&1 &
SCENE_PID=$!
echo "✅ Scene Server started (PID: $SCENE_PID)"

sleep 1

python gameboy_hub.py > logs/gameboy_hub.log 2>&1 &
HUB_PID=$!
echo "✅ Gameboy Hub started (PID: $HUB_PID)"

sleep 1

python agents/claude_agent.py > logs/claude_agent.log 2>&1 &
CLAUDE_PID=$!
echo "✅ Claude Agent started (PID: $CLAUDE_PID)"

sleep 1

python agents/laura_agent.py > logs/laura_agent.log 2>&1 &
LAURA_PID=$!
echo "✅ Laura Agent started (PID: $LAURA_PID)"

# Save PIDs to file for stop script
echo "$SCENE_PID" > .pids
echo "$HUB_PID" >> .pids
echo "$CLAUDE_PID" >> .pids
echo "$LAURA_PID" >> .pids

echo ""
echo "✨ All services running!"
echo ""
echo "🌐 Open your browser to: http://localhost:7860"
echo ""
echo "📋 Logs are in the logs/ directory:"
echo "   - tail -f logs/scene_server.log"
echo "   - tail -f logs/gameboy_hub.log"
echo "   - tail -f logs/claude_agent.log"
echo "   - tail -f logs/laura_agent.log"
echo ""
echo "🛑 To stop all services, run: ./stop_demo.sh"
echo ""
