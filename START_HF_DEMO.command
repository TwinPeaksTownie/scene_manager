#!/bin/bash

# Kill any existing services
pkill -f 'python.*scene_server.py'
pkill -f 'python.*gameboy_hub.py'
pkill -f 'python.*claude_agent.py'
pkill -f 'python.*laura_agent.py'

sleep 2

# Activate virtual environment
source /Users/lauras/Desktop/laura/venv/bin/activate

# Change to project directory
cd /Users/lauras/Desktop/laura/scene_manager_repo/hf_clean

# Start all services in background WITHOUT redirecting output
echo 'Starting Scene Server (port 7860)...'
python scene_server.py &
sleep 2

echo 'Starting Gameboy Hub (port 7861)...'
python gameboy_hub.py &
sleep 2

echo 'Starting Claude Agent (port 8001)...'
cd agents
CLAUDE_AGENT_PORT=8001 python claude_agent.py &
sleep 1

echo 'Starting Laura Agent (port 8002)...'
LAURA_AGENT_PORT=8002 python laura_agent.py &
sleep 2

echo ''
echo '==================================='
echo 'All services started!'
echo '==================================='
echo 'Scene Server:  http://localhost:7860'
echo 'Gameboy Hub:   http://localhost:7861'
echo 'Claude Agent:  http://localhost:8001'
echo 'Laura Agent:   http://localhost:8002'
echo ''
echo 'Web Interface: http://localhost:7861/static/index.html'
echo ''
echo 'Opening web interface in 3 seconds...'
sleep 3

# Open the web interface
open 'http://localhost:7861/static/index.html'

echo ''
echo 'Services running with logs below.'
echo 'Close this window to stop all services.'
echo ''

# Keep terminal open and wait for user to close
function cleanup {
    echo 'Stopping all services...'
    pkill -f 'python.*scene_server.py'
    pkill -f 'python.*gameboy_hub.py'
    pkill -f 'python.*claude_agent.py'
    pkill -f 'python.*laura_agent.py'
    echo 'All services stopped.'
    exit 0
}

trap cleanup EXIT

# Keep script running
tail -f /dev/null
