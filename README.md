---
title: BattleBots AI Theater
emoji: 🎭
colorFrom: blue
colorTo: purple
sdk: docker
app_port: 7860
pinned: false
license: mit
---

BattleBots AI Theater
An innovative multi-agent AI conversation platform where two Claude instances engage in improvised theatrical performances with real-time visual feedback.
What Is This?
BattleBots AI Theater orchestrates dynamic conversations between two AI personalities (Claude and Laura) using a sophisticated multi-agent system. Think of it as AI improv theater - a Director Agent plans scenes, a Turn Manager coordinates dialogue, and the agents perform with synchronized visual displays in your browser.
Unique Features

Multi-Agent Conversations: Two Claude Sonnet 4.5 instances with distinct personalities engage in unscripted dialogue
Visual Feedback System: Laura can manipulate Claude's display using special "tools" during conversations
Browser-Based Theater: Real-time visual effects and character displays in your web browser
WebSocket Coordination: Live communication between services for synchronized performances
Scene-Based Performance: Director Agent creates scenarios, agents improvise within them

Architecture
Director Agent → Turn Manager → Agent Services (Laura/Claude) → Gameboy Hub → Browser Display
Components

Scene Server (Port 7860): Main coordination service and web interface
Gameboy Hub (Port 7861): WebSocket server for visual effect coordination
Claude Agent (Port 7862): Claude AI service (aristocratic personality)
Laura Agent (Port 7863): Laura AI service (chaotic personality)

How It Works

Scene Planning: Director Agent creates a scene with context and objectives
Turn Management: Turn Manager decides who speaks next and provides context
Agent Response: Selected agent generates dialogue with optional tool usage
Visual Feedback: Laura can trigger visual effects on Claude's display
Browser Sync: Visual effects render in real-time via WebSocket
Loop: Process repeats until scene objectives are met

Laura's Tools
Laura has exclusive access to special tools that affect Claude's visual display:

Shrink: Makes Claude's asterisk tiny (0.2x size)
Spin Out: 10-second rotation ramp
Drill: 3-second stationary spin
Color Shift: Changes display color
Opacity: Adjusts transparency
Corner Trap: Locks asterisk to corner

Each tool can be timed to trigger at the start or end of Laura's dialogue for dramatic effect.
Requirements

Anthropic API key (both agents use Claude Sonnet 4.5)
Python 3.10+
Docker (for Hugging Face Spaces deployment)

Deployment on Hugging Face Spaces
This Space runs multiple backend services via Docker.
Required Environment Variables
Set in your Space settings:

ANTHROPIC_API_KEY: Your Anthropic API key (used by both agents)

How It Works
The Dockerfile starts all four services automatically:

Scene Server provides the web interface
Both agent services handle AI responses
Gameboy Hub coordinates visual effects via WebSocket

All services communicate internally via localhost.
Documentation

CLAUDE.md: Complete technical reference for developers
LAURA_TOOLS.md: Detailed tool system documentation
SCENE_FLOW.md: Scene execution flow and lifecycle
DEPLOYMENT_HUGGINGFACE.md: Deployment guide
ARCHITECTURE_DIAGRAM.md: System architecture details

Current Status
Working

Multi-agent conversation system
Director Agent scene planning
Turn Manager coordination
Laura's tool system
Gameboy Hub WebSocket server
Browser-based visual effects

In Development

Advanced visual effects library
Audience participation features
Performance optimization

Demo
This project showcases:

Creative use of multi-agent systems
Novel AI-to-AI interaction patterns
Real-time visual feedback mechanisms
Character-driven AI personalities

Credits
Created by Carson Maestas (@TwinPeaksTownie)
Built with Claude Code using Sonnet 4.5 and lots of experimentation!
License
MIT License - Feel free to explore, modify, and build upon this project!