#!/bin/bash

# Kill any existing services
pkill -f 'python.*scene_server.py'
pkill -f 'python.*claude_agent.py'
pkill -f 'python.*laura_agent.py'
pkill -f 'ngrok http'

sleep 2

# Activate virtual environment
source /Users/lauras/Desktop/laura/venv/bin/activate

# Change to project directory
cd /Users/lauras/Desktop/laura/scene_manager_repo/hf_clean

# Start all services in background
echo '🎬 Starting Unified Scene Server (port 7860)...'
echo '   (Includes WebSocket, static files, and API endpoints)'
python scene_server.py &
SCENE_PID=$!
sleep 3

echo '🎭 Starting Claude Agent (port 8001)...'
cd agents
CLAUDE_AGENT_PORT=8001 python claude_agent.py &
CLAUDE_PID=$!
sleep 1

echo '🎭 Starting Laura Agent (port 8002)...'
LAURA_AGENT_PORT=8002 python laura_agent.py &
LAURA_PID=$!
sleep 2

cd ..

echo ''
echo '==================================='
echo '✅ All services started!'
echo '==================================='
echo 'Scene Server:  http://localhost:7860 (Web UI + WebSocket + API)'
echo 'Claude Agent:  http://localhost:8001 (Internal)'
echo 'Laura Agent:   http://localhost:8002 (Internal)'
echo ''

# Wait for scene server to be ready
echo '⏳ Waiting for scene server to be ready...'
for i in {1..10}; do
    if curl -s http://localhost:7860/health > /dev/null 2>&1; then
        echo '✅ Scene server is ready!'
        break
    fi
    sleep 1
done

echo ''
echo '🌐 Starting ngrok tunnel on Scene Server (port 7860)...'
ngrok http 7860 --log=stdout > /tmp/ngrok.log 2>&1 &
NGROK_PID=$!
sleep 3

# Extract ngrok URL
echo '⏳ Getting ngrok URL...'
NGROK_URL=""
for i in {1..10}; do
    NGROK_URL=$(curl -s http://localhost:4040/api/tunnels | grep -o '"public_url":"https://[^"]*' | head -1 | cut -d'"' -f4)
    if [ ! -z "$NGROK_URL" ]; then
        break
    fi
    sleep 1
done

echo ''
echo '==================================='
echo '🚀 SELF-HOSTED DEMO READY!'
echo '==================================='
if [ ! -z "$NGROK_URL" ]; then
    echo "Public URL: $NGROK_URL"
    echo ''
    echo 'Share this URL with others to access your demo!'
    echo ''
    echo "Web Interface: $NGROK_URL/static/index.html"

    # Open web interface
fi

echo ''
echo 'Services running. Press Ctrl+C to stop all services.'
echo ''

# Cleanup function
function cleanup {
    echo ''
    echo '🛑 Stopping all services...'
    pkill -f 'python.*scene_server.py'
    pkill -f 'python.*claude_agent.py'
    pkill -f 'python.*laura_agent.py'
    pkill -f 'ngrok http'
    echo '✅ All services stopped.'
    exit 0
}

trap cleanup EXIT SIGINT SIGTERM

# Keep script running
tail -f /dev/null
