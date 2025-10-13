#!/bin/bash
# Stop all BattleBots demo services

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${YELLOW}🛑 Stopping BattleBots demo services...${NC}"

if [ -f .demo_pids ]; then
    PIDS=$(cat .demo_pids)
    for PID in $PIDS; do
        if ps -p $PID > /dev/null 2>&1; then
            kill $PID 2>/dev/null && echo -e "${GREEN}✅ Stopped process $PID${NC}"
        fi
    done
    rm -f .demo_pids
else
    echo -e "${YELLOW}⚠️  No .demo_pids file found. Searching for processes...${NC}"
    
    # Kill scene_server.py
    pkill -f "python.*scene_server.py" && echo -e "${GREEN}✅ Stopped scene_server${NC}"
    
    # Kill gameboy_hub.py
    pkill -f "python.*gameboy_hub.py" && echo -e "${GREEN}✅ Stopped gameboy_hub${NC}"
    
    # Kill ngrok
    pkill -f "ngrok.*start" && echo -e "${GREEN}✅ Stopped ngrok${NC}"
fi

echo -e "${GREEN}🎭 All services stopped${NC}"
