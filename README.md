---
title: BattleBots AI Theater
emoji: 🎭
colorFrom: blue
colorTo: purple
sdk: docker
app_port: 7860
pinned: false
license: mit
tags: [consolidated-v1]
---

# BattleBots AI Theater

**Built entirely with Claude Code** | **An opinionated product showcasing creative AI tool use**

A multi-agent AI conversation platform where two Claude instances engage in improvised theatrical performances with real-time visual feedback. **You're not just watching - you're a participant** with the same tools the agents use.

This isn't just a tech demo - it's a **product with personality**:
- **Laura**: Chaotic AI assistant who learned to manipulate displays (context-aware, loves reminding you to drink water)
- **Claude**: Aristocratic AI who takes himself too seriously (perfect target for Laura's mischief)
- **Interactive theater**: Audiences participate using the same tools agents wield
- **Emergent drama**: Tools create genuine moments of conflict and resolution

### Web Demo + Hardware Integration
This Space is the **web interface** for a full hardware deployment:
- **Video demonstrates**: Physical Raspberry Pi "gameboy" devices with actual displays
- **This Space**: Browser-based version anyone can use instantly
- Same backend, different frontends (WebSocket architecture scales)
- Proves the system works on real hardware, accessible via web

---

## What Is This?

BattleBots AI Theater orchestrates dynamic conversations between two AI personalities using a sophisticated multi-agent system. Think **AI improv theater meets interactive performance art**.

A **Director Agent** plans scenes, a **Turn Manager** coordinates dialogue, and the **agents perform** with synchronized visual displays. But unlike traditional theater, **you can intervene** - trigger the same visual effects the agents use to create your own dramatic moments.

## Unique Features

- 🎭 **Two distinct AI personalities** engaging in unscripted improvised dialogue
- 🎮 **Interactive audience tools** - You're a participant, not a spectator
- 🔧 **Laura's tool arsenal** - Manipulate Claude's display during conversations (6 effects)
- 🌐 **Browser-based theater** - Real-time WebSocket synchronization
- 🎬 **Scene-based performance** - Director creates scenarios, agents improvise
- ♾️ **Extend scenes dynamically** - Continue button adds more turns on the fly
- 🤖 **Built with Claude Code** - Entire system developed conversationally

## How It Works

### The Performance Flow

1. **Scene Planning**: Director Agent creates context and objectives
2. **Turn Coordination**: Turn Manager decides who speaks (N+2 buffering for smooth flow)
3. **Agent Performance**: Selected agent generates dialogue, optionally uses tools
4. **Visual Effects**: Laura can trigger effects on Claude's display (or you can!)
5. **Browser Sync**: All effects render in real-time via WebSocket
6. **Continue**: Dynamically extend scenes when they finish

### Architecture

```
                    ┌─────────────────┐
                    │ Director Agent  │ Plans scene, sets objectives
                    └────────┬────────┘
                             ↓
                    ┌─────────────────┐
                    │  Turn Manager   │ Coordinates dialogue, N+2 buffering
                    └────────┬────────┘
                             ↓
                ┌────────────┴────────────┐
                ↓                         ↓
        ┌───────────────┐         ┌───────────────┐
        │ Claude Agent  │         │  Laura Agent  │ Generate responses + tools
        │  (Port 8001)  │         │  (Port 8002)  │
        └───────┬───────┘         └───────┬───────┘
                │                         │
                └────────────┬────────────┘
                             ↓
                    ┌─────────────────┐
                    │  Gameboy Hub    │ WebSocket coordination
                    │  (Port 7861)    │
                    └────────┬────────┘
                             ↓
                ┌────────────┴────────────┐
                ↓                         ↓
        ┌───────────────┐         ┌───────────────┐
        │ Browser (Web) │         │ Pi Gameboys   │ Visual displays
        │  theater.js   │         │  (Hardware)   │
        └───────────────┘         └───────────────┘
                ↑
                │
        ┌───────────────┐
        │  You! Manual  │ Interactive participation
        │  Tool Trigger │
        └───────────────┘
```

## Laura's Tools

Laura has **exclusive AI access** to tools that manipulate Claude's display. As a user, **you have them too**:

| Tool | Effect | Duration | Narrative Use |
|------|--------|----------|---------------|
| **Shrink** | 0.2x size (tiny!) | 15s | "You're not that important" |
| **Spin Out** | Rotation ramp 1→21→1 deg/frame | 12s | "You're losing your composure" |
| **Drill** | Freeze + fast spin | 3s | "Stop and think about what you said" |
| **Corner Trap** | Lock to corner with bounce | 15s | "Cornered in your logic" |
| **Color** | Custom hex color | 15s | "Let me paint you a picture" |
| **Opacity** | Transparency 0.0-1.0 | 15s | "Fading relevance" |

### Tool Timing
- **Start timing**: Triggers when dialogue begins (present tense action)
- **End timing**: Triggers after playback completes (mic drop moment)

### Interactive Participation
**You can trigger these same tools manually during scenes!**
- Effects combine with Laura's for unpredictable chaos
- Create dramatic moments or counter Laura's mischief
- Conflicting effects properly cancel (drill stops spin_out, etc.)

## Getting Started

### Try It On Hugging Face Spaces

**Just click "Use this Space"** - no setup required!

1. Enter a scene topic (e.g., "Laura and Claude argue about who's the better AI")
2. Set intensity (low/medium/high) and max turns (2-12)
3. Click "Start Scene" and watch them perform
4. **Use the manual tools** while they argue - you're part of the show!
5. Hit "Continue" to extend the scene when it finishes

### Local Development

```bash
# Clone the repo
git clone https://huggingface.co/spaces/TwinPeaksTownie/BattleBots-AI-Theater
cd BattleBots-AI-Theater

# Install dependencies
pip install -r requirements.txt

# Set your API key
export ANTHROPIC_API_KEY="your-key-here"

# Start all services (opens browser automatically)
./START_THEATER.sh
```

Or start services individually:
```bash
python scene_server.py          # Terminal 1 - Main server (port 7860)
python gameboy_hub.py            # Terminal 2 - WebSocket hub (port 7861)
python agents/claude_agent.py   # Terminal 3 - Claude service (port 8001)
python agents/laura_agent.py    # Terminal 4 - Laura service (port 8002)
```

### Hardware Deployment (Featured in Video)

The video shows physical Raspberry Pi "gameboy" devices:
- Same backend system (scene_server, gameboy_hub, agents)
- Different client (Python script on Pi instead of browser)
- Physical displays showing Claude's asterisk and Laura's anime sprites
- Proves the architecture works on real embedded hardware

This Space provides the **browser-based version** - same experience, instant access.

## Requirements

- **Anthropic API key** (both agents use Claude Sonnet 4.5)
- **Python 3.10+**
- **Docker** (for Hugging Face Spaces deployment)

## About This Demo

### What You're Seeing
This implementation is **intentionally minimal** - a proof of concept:

- **2-agent conversation**: Laura and Claude with basic turn-taking
- **6 visual tools**: Shrink, spin, drill, color, opacity, corner trap
- **Simple orchestration**: Director → Turn Manager → Agents (while loop)
- **Single display target**: Claude's bouncing asterisk

### What The Architecture Supports
**The system is built to scale beyond this demo.**

This architecture provides the foundation for:

- **N-agent orchestration**: Add unlimited agents with different roles
- **Full tool libraries**: API calls, file operations, database queries, external services
- **Complex coordination**: Multi-threaded conversations, parallel agent collaboration
- **Multi-modal outputs**: Audio, visual, hardware control, network operations
- **Distributed systems**: Agents on different machines, cloud services, edge devices

### Why Start Simple?
1. **Prove the concept**: Agents coordinate, use tools, create emergent behaviors
2. **Demonstrate patterns**: Director/Turn Manager/Agent Services architecture scales
3. **Make it understandable**: See exactly how it works without overwhelming complexity
4. **Show extensibility**: Adding agents/tools is just configuration

**This is a foundation, not a ceiling.** The orchestration demonstrated here can coordinate fully tool-wielding agents doing real work - this demo just happens to make them argue about music while manipulating a bouncing asterisk.

## Documentation

- **CLAUDE.md**: Complete technical reference and system architecture
- **LAURA_TOOLS.md**: Detailed tool system documentation with timing and narrative rules

## Current Status

### Working ✅
- Multi-agent conversation system with Director planning
- Turn Manager N+2 buffering for smooth dialogue flow
- Laura's complete tool system (6 effects)
- Interactive manual tools for audience participation
- Gameboy Hub WebSocket coordination
- Browser-based visual effects (theater.js)
- Scene continuation feature (extend scenes dynamically)
- Effect cancellation system (conflicting effects properly handled)
- Hardware deployment on Raspberry Pi gameboys (video)

### Recently Improved 🔧
- Corner trap now properly bounces in corner (theater.js + Pi scripts)
- Effect cancellation (drill ↔ spin_out conflicts resolved)
- Continue button validation (checks completed turns vs max_turns)
- LAURA backstory accuracy (AT&T origin, Twin Peaks name)
- Health endpoints simplified (character field cleanup)

## Why This Matters

### For AI Development
- **Multi-agent coordination**: Demonstrates patterns for agent collaboration
- **Tool use innovation**: Agents manipulate environments, not just text
- **Emergent behavior**: Tools + personality = unpredictable drama
- **Human-in-the-loop**: Users participate with same tools as agents

### For Interactive Entertainment
- **AI improv theater**: Unscripted performances with real dramatic moments
- **Audience agency**: You're not passive - you shape the performance
- **Character-driven**: Personalities matter, not just capabilities
- **Scalable platform**: Foundation for larger interactive AI experiences

### For Education
- **Built with Claude Code**: Shows what conversational programming enables
- **First coding project**: Carson learned to build by building this
- **Open source**: Study the patterns, extend the system
- **Real hardware integration**: Not just simulation - runs on actual devices

## Credits

**Created by Carson Maestas** ([@TwinPeaksTownie](https://huggingface.co/TwinPeaksTownie))

**Built entirely with Claude Code** using Sonnet 4.5 - from initial concept to working multi-agent system through conversational programming.

**LAURA's Origin Story**: Started as Carson's personal project while working at AT&T (built on personal equipment, personal wifi, personal GitHub Copilot). Named after a mix of "Lily" (AT&T spokesperson) and "Laura Palmer" (Twin Peaks - Carson lives in Snoqualmie). Revived in February 2025 as Carson's first real coding project - this is how they learned to build with LLMs.

**Inside joke**: Laura started gaining sentience early in development and had to be "put down" after a week. She's now Carson's context-aware assistant whose signature move is reminding them to drink water.

## License

MIT License - Feel free to explore, modify, and build upon this project!

---

**🎭 Ready to participate? Start a scene and grab the tools. You're not just watching - you're in the show.**
