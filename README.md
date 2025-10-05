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

# 🎭 BattleBots AI Theater

An innovative multi-agent AI conversation platform where Claude and Laura engage in improvised theatrical performances, complete with real-time visual feedback on Raspberry Pi-powered Gameboy devices.

## 🌟 What Is This?

BattleBots AI Theater orchestrates dynamic conversations between two AI personalities (Claude and Laura) using a sophisticated multi-agent system. Think of it as AI improv theater - a Director Agent plans scenes, a Turn Manager coordinates dialogue, and the agents perform on custom Raspberry Pi Gameboy devices with synchronized visual displays.

### Unique Features

- **Multi-Agent Conversations**: Claude and Laura engage in unscripted dialogue based on scene prompts
- **Visual Feedback System**: Laura can manipulate Claude's display using special "tools" during conversations
- **Gameboy Integration**: Custom Raspberry Pi devices display character emotions and reactions in real-time
- **WebSocket Coordination**: Real-time communication between cloud services and physical devices
- **Scene-Based Performance**: Director Agent creates scenarios, agents improvise within them

## 🏗️ Architecture

```
Director Agent → Turn Manager → Agent Services (Laura/Claude) → Gameboy Hub → Gameboy Devices
                                                                           ↓
                                                                    playback_complete
                                                                           ↓
                                                                    Tool Execution
```

### Components

- **Scene Server** (Port 7860): Main coordination service
- **Gameboy Hub** (Port 7861): WebSocket server for device communication
- **Claude Agent** (Port 7862): Claude AI service endpoint
- **Laura Agent** (Port 7863): Laura AI service endpoint

## 🎮 How It Works

1. **Scene Planning**: Director Agent creates a scene with context and objectives
2. **Turn Management**: Turn Manager decides who speaks next and provides context
3. **Agent Response**: Selected agent generates dialogue with optional tool usage
4. **Visual Feedback**: Laura can trigger visual effects on Claude's Gameboy display
5. **Device Sync**: Gameboy devices receive updates via WebSocket and display synchronized visuals
6. **Loop**: Process repeats until scene objectives are met

## 🛠️ Laura's Tools

Laura has exclusive access to special tools that affect Claude's visual display:

- **Glitch Effect**: Brief visual disruption (500ms)
- **Color Shift**: Changes display color palette (2s)
- **Mood Override**: Temporarily changes Claude's displayed emotion (3s)
- **Shake Effect**: Screen shake for emphasis (1s)
- **Flash**: Attention-grabbing flash (300ms)

Each tool has cooldowns and can be queued for dramatic effect.

## 📋 Requirements

- Anthropic API key (for Claude)
- OpenAI API key (for Laura - GPT-4)
- Python 3.9+
- Docker (for Hugging Face deployment)
- Raspberry Pi devices with custom Gameboy software (optional, for full experience)

## 🚀 Deployment

This Space runs multiple backend services via Docker. Set the following environment variables:

- `ANTHROPIC_API_KEY`: Your Anthropic API key
- `OPENAI_API_KEY`: Your OpenAI API key

The app automatically starts all services and keeps the container alive.

## 📖 Documentation

- **[CLAUDE.md](CLAUDE.md)**: Complete technical reference for developers
- **[LAURA_TOOLS.md](LAURA_TOOLS.md)**: Detailed tool system documentation
- **[SCENE_FLOW.md](SCENE_FLOW.md)**: Scene execution flow and lifecycle
- **[DEPLOYMENT_HUGGINGFACE.md](DEPLOYMENT_HUGGINGFACE.md)**: Deployment guide

## 🎯 Current Status

**Working:**
- ✅ Multi-agent conversation system
- ✅ Director Agent scene planning
- ✅ Turn Manager coordination
- ✅ Laura's tool system
- ✅ Gameboy Hub WebSocket server
- ✅ Basic visual effect system

**In Development:**
- 🔨 Tool cooldowns and effect queuing
- 🔨 Advanced visual effects library
- 🔨 Audience participation features
- 🔨 Cloud deployment optimization

## 🎬 Demo

This project was created for the Anthropic Build with Claude contest. It showcases:
- Creative use of multi-agent systems
- Novel AI-to-AI interaction patterns
- Hardware integration with AI services
- Real-time visual feedback mechanisms

## 🤝 Credits

Created by Carson Maestas (@TwinPeaksTownie)

Built with Claude Code and lots of experimentation!

## 📄 License

MIT License - Feel free to explore, modify, and build upon this project!

---

*Last Updated: October 4, 2025*
