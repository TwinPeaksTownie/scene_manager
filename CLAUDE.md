# Scene Manager - Technical Reference

**Contest Submission**: Multi-agent improv conversations with visual feedback on Raspberry Pi gameboy devices

---

## System Architecture

### High-Level Flow
```
Director Agent → Turn Manager → Agent Services (Laura/Claude) → Gameboy Hub → Gameboy Devices
                                                                           ↓
                                                                    playback_complete
                                                                           ↓
                                                                    Tool Execution
```

### Components

**1. Director Agent** (`director_agent.py`)
- Plans scenes with LLM (Anthropic API)
- Chooses first speaker and scene objective
- Provides initial setup for turn manager

**2. Turn Manager** (`turn_manager.py`)
- Orchestrates turn flow (N+2 buffering)
- Calls agent services for dialogue generation
- Distributes dialogue to gameboy_hub
- Handles playback_complete signals

**3. Agent Services** (Ports 8001, 8002)
- **Claude Agent** (port 8001): `agents/claude_agent.py`
  - Aristocratic AI personality
  - SVG asterisk animation
- **Laura Agent** (port 8002): `agents/laura_agent.py`
  - Chaotic Best Buy employee AI
  - Anime sprite animations
  - **Exclusive tool access**: `fuck_with_claude`

**4. Gameboy Hub** (`gameboy_hub.py`, port 1025)
- WebSocket server for gameboy devices
- Routes dialogue and tool commands
- Handles tool timing (start vs end)
- Forwards playback_complete signals

**5. Scene Server** (`scene_server.py`, port 8787)
- HTTP API for starting/stopping scenes
- Manages turn_manager lifecycle
- Proxied by gameboy_hub for convenience

---

## Network Configuration

### Devices

| Device | IP Address | Role | Display |
|--------|------------|------|---------|
| Claude Gameboy | 192.168.0.38 | Claude's display | GPi Case2 (640x480) |
| Laura Gameboy | 192.168.0.217 | Laura's display | GPi Case2 (640x480) |
| Auxiliary Display | 192.168.0.124 | Extra visual feedback | Pi device |
| Hub Server | localhost | Orchestration | Mac |

### Ports

- **1025**: Gameboy Hub (WebSocket + HTTP)
- **8787**: Scene Server (HTTP)
- **8001**: Claude Agent Service (HTTP)
- **8002**: Laura Agent Service (HTTP)

### WebSocket Protocol

**Devices → Hub:**
```json
{"type": "device_registration", "speaker": "claude"}
{"type": "playback_complete", "turn": 3}
```

**Hub → Devices:**
```json
{"type": "dialogue", "speaker": "laura", "turn": 3, "text": "...", "is_first": false, "tool": {...}}
{"type": "play_signal"}
{"type": "conversation_reset"}
{"type": "star_manipulation", "action": "shrink", "parameters": {}}
```

---

## Laura's Tools System

Laura has exclusive access to manipulate Claude's bouncing asterisk display during arguments.

### Tool: `fuck_with_claude`

**Actions:**
- `shrink`: 0.2x size for 15s
- `spin_out`: Rotation ramp 1→21 deg/frame over 2s, down over 10s (12s total)
- `drill`: Stop movement, spin in place for 3s
- `corner_trap`: Lock to nearest corner for 15s
- `color`: Change color (hex parameter) for 15s
- `opacity`: Adjust transparency (0.0-1.0) for 15s

**Timing:**
- `timing="start"`: Execute when dialogue begins playing
- `timing="end"`: Execute after playback_complete signal

**Implementation Flow:**
1. Laura's LLM decides to use tool (rare, 0-2 times per scene)
2. Agent returns tool data with dialogue
3. Turn manager passes tool to gameboy_hub
4. Hub executes based on timing:
   - start: Immediate execution
   - end: Store in `pending_tools`, execute on playback_complete
5. Hub sends WebSocket message to Claude's gameboy
6. Gameboy activates effect in animation loop

**Narrative Consistency:**
- Laura's dialogue must match timing (present tense for "start", mic drop for "end")
- Claude's next turn gets VISUAL CONTEXT note explaining what Laura did

See `LAURA_TOOLS.md` for complete documentation.

---

## Files & Scripts

### Core Services
- `scene_server.py` - HTTP API for scene control
- `gameboy_hub.py` - WebSocket hub for devices
- `turn_manager.py` - Turn orchestration
- `director_agent.py` - Scene planning

### Agent Services
- `agents/claude_agent.py` - Claude character service
- `agents/laura_agent.py` - Laura character service (with tools)

### Gameboy Clients
- `/tmp/gameboy_receiver_v8.py` - Claude's gameboy (latest, on Pi @ .38)
- `claude_gameboy.py` - Archived version
- `laura_gameboy.py` - Laura's gameboy client
- `auxiliary_display_receiver.py` - Auxiliary Pi display

### Documentation
- `LAURA_TOOLS.md` - Complete tool system documentation
- `CLAUDE.md` - This file (technical reference)
- `/Users/lauras/Desktop/laura/CLAUDE.md` - Main behavioral instructions

### Startup Scripts
```bash
# Start scene server
python scene_server.py

# Start gameboy hub
source ../../venv/bin/activate && python gameboy_hub.py

# Start agent services
python agents/claude_agent.py
python agents/laura_agent.py

# On gameboy devices
python3 gameboy_receiver_v8.py  # Claude's Pi
python3 laura_gameboy.py         # Laura's Pi
```

---

## API Reference

### Scene Server (port 8787)

**Start Scene:**
```bash
curl -X POST http://localhost:8787/scene/start \
  -H "Content-Type: application/json" \
  -d '{
    "topic": "Claude stole Laura'\''s micro napping pad",
    "participants": ["claude", "laura"],
    "intensity": "medium"
  }'
```

**Stop Scene:**
```bash
curl -X POST http://localhost:8787/scene/stop
```

**Scene Status:**
```bash
curl http://localhost:8787/scene/status
```

### Gameboy Hub (port 1025)

**Health Check:**
```bash
curl http://localhost:1025/health
```

**Manual Tool Trigger (testing):**
```bash
curl -X POST http://localhost:1025/api/manipulate_star \
  -H "Content-Type: application/json" \
  -d '{"action": "shrink"}'

curl -X POST http://localhost:1025/api/manipulate_star \
  -H "Content-Type: application/json" \
  -d '{"action": "color", "parameters": {"color": "#4ae7f1"}}'
```

---

## Current State

### Working Features
- ✅ 6-turn scenes with 2 participants
- ✅ Director scene planning
- ✅ N+2 buffering (pre-generation)
- ✅ Audio-reactive SVG animations (Claude)
- ✅ Anime sprite animations (Laura)
- ✅ Laura's tool system (6 effects)
- ✅ Tool timing (start/end)
- ✅ Narrative consistency (visual context for Claude)
- ✅ Collision boundary fix for shrink effect
- ✅ Cached sprite rendering for color changes
- ✅ WebSocket device communication

### Known Issues
- Claude Code 2.0.x bug: Background bash tasks cause persistent system notices
- Tool spam prevention relies on LLM instruction (no hard limit)

---

## Development Roadmap

### Immediate (Contest Submission)
- [ ] Test full scene with Laura using tools
- [ ] Deploy updated gameboy_receiver_v8.py to Claude's Pi
- [ ] Record demo video for judges
- [ ] Polish LAURA_TOOLS.md for submission

### Short-term Enhancements
- [ ] Add tool cooldowns (prevent LLM spam)
- [ ] Effect queuing system (multiple tools in sequence)
- [ ] Visual feedback on Laura's gameboy when she triggers tools
- [ ] Dynamic effect durations (LLM chooses severity)
- [ ] Combo effects (multiple simultaneous)

### Medium-term Features
- [ ] 3+ participant scenes
- [ ] Custom agent personalities via config
- [ ] Scene templates (comedy, debate, storytelling)
- [ ] Audience participation mode
- [ ] Recording/playback of scenes

### Long-term Vision
- [ ] Cloud deployment for remote gameboys
- [ ] Mobile app for scene control
- [ ] AI-generated scene suggestions
- [ ] Integration with BattleBots Demo app
- [ ] Multi-room scenes (devices in different locations)

---

## Contest Judge Appeal

**What makes this special:**

1. **Multi-modal AI Conversation**: LLMs generating dialogue + visual effects
2. **Real Hardware Integration**: Raspberry Pi devices with physical displays
3. **Tool Use Innovation**: Laura manipulates Claude's display during arguments
4. **Narrative Timing**: Tools sync with audio playback for dramatic effect
5. **Character Personality**: Agents have distinct voices and behaviors
6. **Clean Architecture**: Separation of concerns (agents, hub, devices)
7. **Extensible Design**: Easy to add new tools, effects, or characters

**Technical Highlights:**
- Anthropic API with prompt caching
- WebSocket coordination
- N+2 buffering for smooth playback
- Audio-reactive animations
- SVG rendering optimization
- Async Python architecture

---

*Last updated: October 2, 2025 - Tool system complete, ready for testing*
