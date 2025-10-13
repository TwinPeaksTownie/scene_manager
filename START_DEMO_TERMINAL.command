#!/bin/bash
# Tastefully Tawdry Tool Use Demo - Terminal Launcher
# Shows all startup output in terminal

# Colors for pretty output
RED='\033[0;31m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
PURPLE='\033[0;35m'
NC='\033[0m' # No Color

echo -e "${PURPLE}╔═══════════════════════════════════════════════════╗${NC}"
echo -e "${PURPLE}║  Tastefully Tawdry Tool Use Demo - Starting...   ║${NC}"
echo -e "${PURPLE}╚═══════════════════════════════════════════════════╝${NC}"
echo ""

# Kill any existing services
echo -e "${YELLOW}🧹 Cleaning up existing services...${NC}"
pkill -f 'python.*scene_server.py' 2>/dev/null
pkill -f 'python.*claude_agent.py' 2>/dev/null
pkill -f 'python.*laura_agent.py' 2>/dev/null
pkill -f 'ngrok' 2>/dev/null
sleep 2

# Activate virtual environment
source /Users/lauras/Desktop/laura/venv/bin/activate

# Change to project directory
cd /Users/lauras/Desktop/laura/scene_manager_repo/hf_clean

# Start all services in background with logs
echo -e "${GREEN}🎬 Starting Scene Server (port 7860)...${NC}"
echo -e "   ${BLUE}(Web UI + WebSocket + API)${NC}"
python scene_server.py > logs/scene_server.log 2>&1 &
SCENE_PID=$!
sleep 3

echo -e "${GREEN}🎭 Starting Claude Agent (port 8001)...${NC}"
cd agents
CLAUDE_AGENT_PORT=8001 python claude_agent.py > ../logs/claude_agent.log 2>&1 &
CLAUDE_PID=$!
sleep 1

echo -e "${GREEN}🎭 Starting Laura Agent (port 8002)...${NC}"
LAURA_AGENT_PORT=8002 python laura_agent.py > ../logs/laura_agent.log 2>&1 &
LAURA_PID=$!
sleep 2

cd ..

echo ""
echo -e "${GREEN}═══════════════════════════════════════════════════${NC}"
echo -e "${GREEN}✅ All services started!${NC}"
echo -e "${GREEN}═══════════════════════════════════════════════════${NC}"
echo -e "${BLUE}Scene Server:${NC}  http://localhost:7860 (Web UI + WebSocket + API)"
echo -e "${BLUE}Claude Agent:${NC}  http://localhost:8001 (Internal)"
echo -e "${BLUE}Laura Agent:${NC}   http://localhost:8002 (Internal)"
echo ""

# Wait for scene server to be ready
echo -e "${YELLOW}⏳ Waiting for scene server to be ready...${NC}"
for i in {1..10}; do
    if curl -s http://localhost:7860/health > /dev/null 2>&1; then
        echo -e "${GREEN}✅ Scene server is ready!${NC}"
        break
    fi
    sleep 1
done

echo ""
echo -e "${PURPLE}🌐 Starting ngrok tunnel with custom domain...${NC}"
ngrok start scene-server --config ngrok.yml --log=stdout > logs/ngrok.log 2>&1 &
NGROK_PID=$!
sleep 3

echo ""
echo -e "${PURPLE}═══════════════════════════════════════════════════${NC}"
echo -e "${PURPLE}🚀 DEMO READY!${NC}"
echo -e "${PURPLE}═══════════════════════════════════════════════════${NC}"
echo -e "${GREEN}🌍 Public URL:${NC} ${BLUE}https://twinpeakstownie-demo.ngrok.app${NC}"
echo ""
echo -e "${GREEN}📱 Web Interface:${NC} ${BLUE}https://twinpeakstownie-demo.ngrok.app/static/index.html${NC}"
echo ""
echo -e "${YELLOW}💡 Opening in browser in 2 seconds...${NC}"
sleep 2

# Open in default browser
open "https://twinpeakstownie-demo.ngrok.app/static/index.html"

echo ""
echo -e "${YELLOW}📊 Service logs:${NC}"
echo -e "   Scene Server: logs/scene_server.log"
echo -e "   Claude Agent: logs/claude_agent.log"
echo -e "   Laura Agent:  logs/laura_agent.log"
echo -e "   ngrok:        logs/ngrok.log"
echo ""
echo -e "${YELLOW}🔍 To watch logs in real-time:${NC}"
echo -e "   tail -f logs/scene_server.log"
echo ""
echo -e "${RED}⏹  Press Ctrl+C to stop all services${NC}"
echo ""

# Cleanup function
function cleanup {
    echo ""
    echo -e "${YELLOW}🛑 Stopping all services...${NC}"
    pkill -f 'python.*scene_server.py'
    pkill -f 'python.*claude_agent.py'
    pkill -f 'python.*laura_agent.py'
    pkill -f 'ngrok'
    echo -e "${GREEN}✅ All services stopped.${NC}"
    exit 0
}

trap cleanup EXIT SIGINT SIGTERM

# Keep script running
echo -e "${GREEN}✅ Demo running. Waiting for Ctrl+C...${NC}"
tail -f /dev/null
