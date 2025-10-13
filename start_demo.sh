#!/bin/bash
# BattleBots AI Theater - Complete Demo Startup Script
# Starts all services and ngrok tunnels for Hobby plan

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
NC='\033[0m' # No Color

echo -e "${PURPLE}╔════════════════════════════════════════════════════════╗${NC}"
echo -e "${PURPLE}║        BattleBots AI Theater - Demo Launcher          ║${NC}"
echo -e "${PURPLE}╚════════════════════════════════════════════════════════╝${NC}"
echo ""

# Check if ngrok config exists
if [ ! -f "ngrok.yml" ]; then
    echo -e "${RED}❌ ngrok.yml not found!${NC}"
    echo -e "${YELLOW}Please edit ngrok.yml and add your authtoken.${NC}"
    exit 1
fi

# Check if authtoken is set
if grep -q "YOUR_NGROK_AUTHTOKEN_HERE" ngrok.yml; then
    echo -e "${RED}❌ Please set your ngrok authtoken in ngrok.yml${NC}"
    echo -e "${YELLOW}Get your token from: https://dashboard.ngrok.com/get-started/your-authtoken${NC}"
    exit 1
fi

# Create log directory
mkdir -p logs

echo -e "${BLUE}🚀 Starting services...${NC}"
echo ""

# Start scene_server.py
echo -e "${GREEN}▶ Starting Scene Server (port 7860)...${NC}"
python scene_server.py > logs/scene_server.log 2>&1 &
SCENE_PID=$!
echo -e "   PID: $SCENE_PID"
sleep 2

# Start gameboy_hub.py
echo -e "${GREEN}▶ Starting Gameboy Hub (port 7861)...${NC}"
python gameboy_hub.py > logs/gameboy_hub.log 2>&1 &
HUB_PID=$!
echo -e "   PID: $HUB_PID"
sleep 2

# Check if services started successfully
if ! ps -p $SCENE_PID > /dev/null; then
    echo -e "${RED}❌ Scene Server failed to start. Check logs/scene_server.log${NC}"
    exit 1
fi

if ! ps -p $HUB_PID > /dev/null; then
    echo -e "${RED}❌ Gameboy Hub failed to start. Check logs/gameboy_hub.log${NC}"
    kill $SCENE_PID
    exit 1
fi

echo -e "${GREEN}✅ Services started successfully${NC}"
echo ""

# Start ngrok with custom config
echo -e "${BLUE}🌐 Starting ngrok tunnels...${NC}"
ngrok start --all --config ngrok.yml > logs/ngrok.log 2>&1 &
NGROK_PID=$!
echo -e "   PID: $NGROK_PID"
sleep 3

# Check if ngrok started successfully
if ! ps -p $NGROK_PID > /dev/null; then
    echo -e "${RED}❌ ngrok failed to start. Check logs/ngrok.log${NC}"
    kill $SCENE_PID $HUB_PID
    exit 1
fi

echo -e "${GREEN}✅ ngrok tunnels started${NC}"
echo ""

# Get ngrok URLs from API
echo -e "${PURPLE}╔════════════════════════════════════════════════════════╗${NC}"
echo -e "${PURPLE}║                  🎭 DEMO URLS                          ║${NC}"
echo -e "${PURPLE}╚════════════════════════════════════════════════════════╝${NC}"
sleep 2

# Query ngrok API for tunnel info
TUNNELS=$(curl -s http://localhost:4040/api/tunnels 2>/dev/null)

if [ $? -eq 0 ]; then
    echo ""
    echo -e "${GREEN}🎬 Your Demo (Public):${NC}"
    echo -e "   ${BLUE}https://twinpeakstownie-demo.ngrok.app${NC}"
    echo ""
    echo -e "${GREEN}🎮 Gameboy Hub (Local Only):${NC}"
    echo -e "   ${BLUE}http://localhost:7861${NC}"
    echo -e "   ${YELLOW}(Not exposed to internet - for hardware later)${NC}"
    echo ""
    echo -e "${GREEN}🔍 ngrok Inspector:${NC}"
    echo -e "   ${BLUE}http://localhost:4040${NC}"
else
    echo -e "${YELLOW}⚠️  Could not fetch tunnel URLs from ngrok API${NC}"
    echo -e "${YELLOW}   Check manually at: http://localhost:4040${NC}"
fi

echo ""
echo -e "${PURPLE}╔════════════════════════════════════════════════════════╗${NC}"
echo -e "${PURPLE}║                  Process IDs                           ║${NC}"
echo -e "${PURPLE}╚════════════════════════════════════════════════════════╝${NC}"
echo -e "${YELLOW}Scene Server:${NC} $SCENE_PID"
echo -e "${YELLOW}Gameboy Hub:${NC}  $HUB_PID"
echo -e "${YELLOW}ngrok:${NC}        $NGROK_PID"
echo ""
echo -e "${GREEN}📝 Logs saved to logs/ directory${NC}"
echo ""
echo -e "${PURPLE}╔════════════════════════════════════════════════════════╗${NC}"
echo -e "${PURPLE}║  Press Ctrl+C to stop all services                     ║${NC}"
echo -e "${PURPLE}╚════════════════════════════════════════════════════════╝${NC}"

# Save PIDs for cleanup script
echo "$SCENE_PID $HUB_PID $NGROK_PID" > .demo_pids

# Trap Ctrl+C to clean up
cleanup() {
    echo ""
    echo -e "${YELLOW}🛑 Stopping all services...${NC}"
    kill $SCENE_PID $HUB_PID $NGROK_PID 2>/dev/null
    rm -f .demo_pids
    echo -e "${GREEN}✅ All services stopped${NC}"
    exit 0
}

trap cleanup INT TERM

# Keep script running
wait
