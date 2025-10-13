# BattleBots AI Theater - Demo Architecture

## System Diagram

```mermaid
flowchart TB
    subgraph "Frontend (ngrok-connected)"
        UI[Theater.js + Index.html<br/>WebSocket Client]
        Canvas1[Claude Canvas<br/>Bouncing Orange Star]
        Canvas2[Laura Canvas<br/>Anime Sprites]
        ContinueBtn[Continue Scene Button<br/>Checks if prompt changed]
    end

    subgraph "Backend Server - scene_server.py :7860"
        API[FastAPI HTTP/WebSocket Server]
        TurnMgr[Turn Manager<br/>N+2 Buffering Orchestration]
        Director[Director Agent<br/>Scene Planning & Coordination]
        TTS[ElevenLabs TTS Service]
    end

    subgraph "Hub - gameboy_hub.py :7861"
        Hub[WebSocket Hub]
        ToolQueue[Pending Tools Queue<br/>timing: start/end]
    end

    subgraph "Agents"
        LauraAgent["Laura Agent :8002<br/>(Subagent)<br/>+ fuck_with_claude tool<br/>+ while loop"]
        ClaudeAgent["Claude Agent :8001<br/>(Assistant)<br/>Responds to turns"]
    end

    subgraph "Laura's Tool: fuck_with_claude"
        T1[shrink<br/>0.2x size, 15s]
        T2[spin_out<br/>Rotation ramp, 10s]
        T3[drill<br/>Spin in place, 3s]
        T4[corner_trap<br/>Lock to corner, 15s]
        T5[color<br/>Hex color change, 15s]
        T6[opacity<br/>Transparency 0-1, 15s]
    end

    UI -->|1. POST /scene/start| API
    API -->|2. Initialize Scene| Director
    Director -->|3. Scene Plan + private directions| TurnMgr
    TurnMgr -->|4a. Request dialogue + guidance| LauraAgent
    TurnMgr -->|4b. Request dialogue + guidance| ClaudeAgent
    LauraAgent -.->|while loop: check conditions| T1
    LauraAgent -.->|Tool selection| T2
    LauraAgent -.->|Tool selection| T3
    LauraAgent -.->|Tool selection| T4
    LauraAgent -.->|Tool selection| T5
    LauraAgent -.->|Tool selection| T6
    ClaudeAgent -->|5a. Dialogue + mood| TurnMgr
    LauraAgent -->|5b. Dialogue + sprites + tool| TurnMgr
    TurnMgr -->|6. Distribute turn| Hub
    Hub -->|7a. Queue end timing tools| ToolQueue
    Hub -->|7b. Execute start timing tools| Canvas1
    Hub -->|8. WebSocket dialogue message| UI
    UI -->|9. Generate TTS| TTS
    TTS -->|10. Audio file| UI
    UI -->|11. Play audio and display| Canvas1
    UI -->|11. Play audio and display| Canvas2
    UI -->|12. playback_complete| Hub
    Hub -->|13a. Execute end tools| Canvas1
    Hub -->|13b. Forward signal| API
    API -->|14. Trigger N+2 generation| TurnMgr
    ContinueBtn -->|Check if prompt changed| API
    API -->|Prompt unchanged: continue mechanically| TurnMgr
    API -->|Prompt changed: get new guidance| Director
    Director -->|New private directions| TurnMgr
    TurnMgr -.->|15. Next turn loop| LauraAgent

    style Director fill:#764ba2,color:#fff
    style TurnMgr fill:#667eea,color:#fff
    style LauraAgent fill:#e74c3c,color:#fff
    style ClaudeAgent fill:#c04015,color:#fff
    style ToolQueue fill:#f39c12,color:#fff
    style UI fill:#2ecc71,color:#fff
    style ContinueBtn fill:#3498db,color:#fff
```

## Components

### Frontend
- **theater.js**: WebSocket client, canvas rendering, TTS playback
- **index.html**: UI controls, scene configuration, tool testing
- **Access**: https://battlebots-demo.ngrok.app

### Backend Services

#### scene_server.py (Port 7860)
- FastAPI HTTP/WebSocket server
- Turn Manager orchestration
- Director Agent coordination
- TTS generation (ElevenLabs)
- Session management

#### gameboy_hub.py (Port 7861)
- WebSocket hub for device connections
- Tool queueing and execution
- Playback completion handling
- Star manipulation routing

### Agents

#### Director Agent
- Plans scenes (first speaker, objective, private directions)
- Provides turn-by-turn guidance
- **Smart Continue**: Only re-engages on prompt change

#### Laura Agent (Subagent)
- Anthropic API with tool calling
- **fuck_with_claude tool** with 6 actions
- While loop checks tool conditions
- Returns: dialogue + sprites + optional tool

#### Claude Agent (Assistant)
- Simple responder
- No tool access
- Returns: dialogue + mood

## Workflow

### Scene Start
1. User enters prompt, intensity, max_turns
2. Director Agent plans scene (LLM inference)
3. Turn Manager generates Turn 1
4. Distributes to Hub → Frontend
5. TTS plays, canvas displays
6. N+2 buffering begins

### Turn Loop (N+2 Buffering)
- **Turn N**: Currently playing audio
- **Turn N+1**: Already distributed, waiting to play
- **Turn N+2**: Generating in background

When Turn N completes → distribute N+1, generate N+2

### Continue Scene Logic
```python
if scene_prompt_unchanged:
    # Mechanical continuation
    orchestrator.max_turns += additional_turns
    # Resume N+2 buffering (no Director inference)
else:
    # Prompt changed
    new_guidance = await director.provide_new_directions(new_prompt)
    orchestrator.update_directions(new_guidance)
    # Director provides new private directions
```

## Laura's Tool System

### fuck_with_claude Tool

Single tool, 6 actions:
1. **shrink**: 0.2x size for 15s
2. **spin_out**: Rotation ramp over 10s
3. **drill**: Spin in place for 3s
4. **corner_trap**: Lock to corner for 15s
5. **color**: Hex color change for 15s
6. **opacity**: Transparency adjustment for 15s

### Timing System

**start**: Execute when dialogue begins playing
- Tool activates as Laura starts speaking
- Use for effects that accompany the line

**end**: Execute after playback completes
- Tool activates after Laura finishes
- Use for mic drop moments

### Tool Flow

```
LauraAgent (LLM decision)
  → tool data in response
  → Turn Manager packages with dialogue
  → Hub receives and queues by timing
  → Execute at correct moment
  → WebSocket to Canvas1
  → SVG manipulation applied
```

## Network Configuration

### ngrok Hobby Plan
- **scene_server**: https://battlebots-demo.ngrok.app (port 7860)
- **gameboy_hub**: https://battlebots-hub.ngrok.app (port 7861)
- **Inspector**: http://localhost:4040

### Limits
- 3 concurrent endpoints (using 2)
- 5GB bandwidth/month
- 100k HTTP requests/month
- $10 flat rate, no overages

## Key Features

### Multi-Agent Orchestration
- Director coordinates 2+ agents
- Anthropic Prompt Caching for character definitions
- Turn-by-turn private directions

### N+2 Buffering
- Smooth playback without delays
- Pre-generates upcoming turns
- Event-driven architecture

### Tool Use Architecture
- Laura has exclusive tool access
- Timing system syncs with audio playback
- Helper functions at same level as LLM

### WebSocket Coordination
- Real-time communication
- Playback completion signals
- Star manipulation commands

## Demo URLs

| Component | URL | Purpose |
|-----------|-----|---------|
| Main Interface | https://battlebots-demo.ngrok.app | User-facing demo |
| Hub API | https://battlebots-hub.ngrok.app | Device coordination |
| Inspector | http://localhost:4040 | Traffic monitoring |
| Dashboard | https://dashboard.ngrok.com | Usage tracking |

---

*Architecture adapted from LAURA project's 4-tier cache system and main loop coordination patterns.*
