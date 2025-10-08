#!/bin/bash

# BattleBots AI Theater - Stop Script
# Stops all running demo services

echo "🛑 Stopping BattleBots AI Theater Demo..."
echo ""

cd "$(dirname "$0")"

if [ -f .pids ]; then
    while read pid; do
        if ps -p $pid > /dev/null 2>&1; then
            kill $pid
            echo "✅ Stopped process $pid"
        fi
    done < .pids
    rm .pids
    echo ""
    echo "✨ All services stopped"
else
    echo "⚠️  No PID file found, attempting to kill by port..."
    lsof -ti:7860 | xargs kill -9 2>/dev/null && echo "✅ Killed process on port 7860"
    lsof -ti:7861 | xargs kill -9 2>/dev/null && echo "✅ Killed process on port 7861"
    lsof -ti:7862 | xargs kill -9 2>/dev/null && echo "✅ Killed process on port 7862"
    lsof -ti:7863 | xargs kill -9 2>/dev/null && echo "✅ Killed process on port 7863"
    echo ""
    echo "✨ Ports cleared"
fi

echo ""
