#!/bin/bash
# Check ngrok usage stats for Hobby plan monitoring

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}╔════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║         ngrok Hobby Plan Usage Monitor                ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════════════╝${NC}"
echo ""

# Check if ngrok is running
if ! pgrep -f "ngrok.*start" > /dev/null; then
    echo -e "${YELLOW}⚠️  ngrok is not running${NC}"
    echo -e "${YELLOW}   Start demo with: ./start_demo.sh${NC}"
    exit 1
fi

# Query ngrok API
echo -e "${GREEN}📊 Current Session Stats:${NC}"
echo ""

# Get tunnel info
TUNNELS=$(curl -s http://localhost:4040/api/tunnels 2>/dev/null)

if [ $? -eq 0 ]; then
    # Extract tunnel count
    TUNNEL_COUNT=$(echo "$TUNNELS" | grep -o '"name"' | wc -l)
    echo -e "${YELLOW}Active Tunnels:${NC} $TUNNEL_COUNT / 3 (Hobby plan limit)"
    
    # List active tunnels
    echo ""
    echo -e "${GREEN}Active Endpoints:${NC}"
    echo "$TUNNELS" | grep -o '"public_url":"[^"]*' | sed 's/"public_url":"/ - /'
    
    echo ""
    echo -e "${GREEN}📈 Request Stats:${NC}"
    # Get connection stats (requires ngrok API)
    REQUESTS=$(curl -s http://localhost:4040/api/requests/http 2>/dev/null | grep -o '"count":[0-9]*' | head -1 | cut -d: -f2)
    if [ ! -z "$REQUESTS" ]; then
        echo -e "${YELLOW}HTTP Requests (this session):${NC} $REQUESTS"
        
        # Calculate percentage of monthly limit
        PERCENT=$((REQUESTS * 100 / 100000))
        if [ $PERCENT -lt 50 ]; then
            echo -e "${GREEN}Usage:${NC} ${PERCENT}% of 100k monthly limit"
        elif [ $PERCENT -lt 80 ]; then
            echo -e "${YELLOW}Usage:${NC} ${PERCENT}% of 100k monthly limit"
        else
            echo -e "${RED}Usage:${NC} ${PERCENT}% of 100k monthly limit ⚠️"
        fi
    fi
else
    echo -e "${RED}❌ Could not connect to ngrok API${NC}"
    echo -e "${YELLOW}   Check if ngrok is running: pgrep -f ngrok${NC}"
fi

echo ""
echo -e "${BLUE}╔════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  Hobby Plan Limits:                                    ║${NC}"
echo -e "${BLUE}║  - $10 monthly credit                                   ║${NC}"
echo -e "${BLUE}║  - 3 concurrent endpoints                              ║${NC}"
echo -e "${BLUE}║  - 5GB bandwidth                                       ║${NC}"
echo -e "${BLUE}║  - 100k HTTP/S requests                                ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════════════╝${NC}"
echo ""
echo -e "${YELLOW}💡 Tip: Check full usage at https://dashboard.ngrok.com${NC}"
