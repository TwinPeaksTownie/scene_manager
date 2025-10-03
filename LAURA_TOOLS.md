# Laura's Display Manipulation Tools

## Overview
Laura has exclusive access to tools that manipulate Claude's bouncing asterisk display during arguments. These are rare, dramatic moments - not spam. The LLM decides when they're contextually appropriate.

## Tool Philosophy
**Tools should humiliate Claude, not empower him.**

- ✅ shrink, corner_trap, drill - Makes Claude look pathetic
- ❌ teleport, grow, speed_up - Makes Claude look powerful

Tools are **garnish**, not the main course. Laura might use 0-2 tools in an entire 6-turn scene.

## Available Tools

### 1. shrink
**Effect**: Reduces Claude's star to 0.2x size (tiny!)
**Duration**: 15 seconds
**Use case**: "Oh look, your ego matches your screen presence now."

### 2. spin_out
**Effect**: Rotation speed ramps from 0.5 to 10.5 over 5s, then back down over 5s
**Duration**: 10 seconds total
**Use case**: Making a point that leaves Claude spinning

### 3. drill
**Effect**: Stops movement completely, spins rapidly in place
**Duration**: 3 seconds
**Use case**: "Hold still while I explain why you're wrong."

### 4. corner_trap
**Effect**: Locks star to nearest corner with tiny bounce radius
**Duration**: 15 seconds
**Use case**: "Go sit in the corner and think about what you've done."

### 5. color
**Effect**: Changes star color (hex value parameter)
**Duration**: 15 seconds
**Parameters**: `{"color": "#0000FF"}`
**Use case**: "Let me paint you the color of embarrassment."

### 6. opacity
**Effect**: Adjusts transparency (0.0 = invisible, 1.0 = solid)
**Duration**: 15 seconds
**Parameters**: `{"opacity": 0.3}`
**Use case**: "You're already half-invisible to me anyway."

## Tool Timing System

### Two Execution Modes

**start**: Tool executes when dialogue playback begins
- Use for effects that should accompany the line being spoken
- Example: "Watch this, Claude..." *shrinks him as she says it*

**end**: Tool executes after playback_complete signal
- Use for effects that are the punchline after she finishes talking
- Example: "...and that's why you're wrong." *traps him in corner after*

### Why This Matters
The scene uses **N+2 buffering** - turns generate ahead of playback. Without proper timing, tools would execute "from the future" during generation instead of during playback.

## Implementation Flow

### 1. Laura's Agent (laura_agent.py)
```python
self.tools = [
    {
        "name": "fuck_with_claude",
        "description": "Mess with Claude's bouncing asterisk. Use sparingly for dramatic effect.",
        "input_schema": {
            "properties": {
                "action": {"enum": ["shrink", "spin_out", "drill", "color", "opacity", "corner_trap"]},
                "timing": {"enum": ["start", "end"]},
                "parameters": {"color": "...", "opacity": 0.0-1.0}
            }
        },
        "cache_control": {"type": "ephemeral"}  # Cached in prompt
    }
]
```

When Laura generates a response, the LLM can optionally use the tool. The agent returns tool data (doesn't execute):

```python
tool_data = {
    "name": "fuck_with_claude",
    "action": "shrink",
    "timing": "end",
    "parameters": {}
}
```

### 2. Turn Manager (turn_manager.py)
Receives tool data with the dialogue text and packages it in the exchange:

```python
exchange = DialogueExchange(
    turn_number=turn,
    speaker="laura",
    text="Oh look, your ego matches your screen presence now.",
    tool=tool_data  # Attached to exchange
)
```

Passes tool to hub during distribution:

```python
payload = {
    "speaker": "laura",
    "turn": 3,
    "text": "...",
    "is_first": False,
    "tool": tool_data  # Sent to hub
}
```

### 3. Gameboy Hub (gameboy_hub.py)
Receives the tool with dialogue and routes based on timing:

```python
if payload.tool:
    tool = payload.tool
    timing = tool.get("timing", "end")

    if timing == "start":
        # Execute immediately (dialogue starting)
        await execute_tool(tool)
    else:  # timing == "end"
        # Store for execution on playback_complete
        pending_tools[payload.turn] = tool
```

When playback completes, executes pending tools:

```python
async def handle_playback_complete(turn):
    if turn in pending_tools:
        tool = pending_tools.pop(turn)
        await execute_tool(tool)  # NOW execute the tool
```

### 4. Execute Tool (gameboy_hub.py)
Routes tool to Claude's gameboy via WebSocket:

```python
async def execute_tool(tool):
    if tool["name"] == "fuck_with_claude":
        if "claude" in connections:
            message = {
                "type": "star_manipulation",
                "action": tool["action"],  # shrink, drill, etc.
                "parameters": tool.get("parameters", {})
            }
            await connections["claude"].send_text(json.dumps(message))
```

### 5. Claude's Gameboy (gameboy_receiver_v8.py)
Receives WebSocket message and activates effect:

```python
elif msg_type == 'star_manipulation':
    action = data.get('action')
    parameters = data.get('parameters', {})
    self.handle_star_manipulation(action, parameters)
```

Stores effect state:

```python
def handle_star_manipulation(self, action, parameters):
    if action == 'shrink':
        self.animator.effects["shrink"] = {
            "active": True,
            "start_time": time.time(),
            "duration": 15
        }
```

Applies effect each animation frame:

```python
def update_animation(self):
    base_scale = self.current_scale

    # Check if shrink effect is active
    if "shrink" in self.effects and self.effects["shrink"].get("active"):
        effect = self.effects["shrink"]
        if current_time - effect["start_time"] < effect["duration"]:
            base_scale *= 0.2  # Tiny!
        else:
            self.effects["shrink"]["active"] = False

    # Apply scale to sprite...
```

## Testing Tools Manually

### Via HTTP to Hub
```bash
# Shrink
curl -X POST http://localhost:1025/api/manipulate_star \
  -H "Content-Type: application/json" \
  -d '{"action": "shrink"}'

# Color (with parameters)
curl -X POST http://localhost:1025/api/manipulate_star \
  -H "Content-Type: application/json" \
  -d '{"action": "color", "parameters": {"color": "#FF0000"}}'

# Opacity (with parameters)
curl -X POST http://localhost:1025/api/manipulate_star \
  -H "Content-Type: application/json" \
  -d '{"action": "opacity", "parameters": {"opacity": 0.3}}'
```

### Via Scene
Run a scene and Laura will naturally use tools when contextually appropriate:

```bash
curl -X POST http://localhost:8787/scene/start \
  -H "Content-Type: application/json" \
  -d '{
    "topic": "Claude stole Laura'\''s micro napping pad",
    "participants": ["claude", "laura"]
  }'
```

## Architecture Diagram

```
┌─────────────────┐
│  Laura's Agent  │  LLM decides to use tool (optional)
│  (port 8002)    │  Returns tool data with dialogue
└────────┬────────┘
         │ tool_data = {name, action, timing, parameters}
         ▼
┌─────────────────┐
│  Turn Manager   │  Attaches tool to DialogueExchange
│                 │  Sends to hub with dialogue
└────────┬────────┘
         │ {speaker, turn, text, tool}
         ▼
┌─────────────────┐
│  Gameboy Hub    │  Routes based on timing:
│  (port 1025)    │  - start: execute immediately
│                 │  - end: store in pending_tools
└────────┬────────┘
         │ WebSocket: {type: "star_manipulation", action, parameters}
         ▼
┌─────────────────┐
│ Claude Gameboy  │  Receives command via WebSocket
│  (Pi @ .38)     │  Activates effect in animator
│                 │  Applies effect each frame
└─────────────────┘
```

## Why This Design Works

1. **Separation of Concerns**: Laura's agent doesn't know about WebSockets or devices
2. **Proper Timing**: Tools execute during playback, not generation
3. **Flexibility**: Easy to add new tools or change durations
4. **LLM Control**: Model decides when tools are dramatically appropriate
5. **Caching**: Tools are cached in Laura's prompt (minimal token cost)

## Future Enhancements

Potential additions (not implemented):
- **Combo effects**: Multiple effects at once
- **Dynamic durations**: LLM chooses duration based on severity
- **Visual feedback**: Laura's gameboy shows when she triggers a tool
- **Tool cooldowns**: Prevent spam if LLM goes rogue
- **Effect queuing**: Multiple tools in sequence

## Contest Judge Appeal

This system demonstrates:
- ✅ Multi-device coordination via WebSocket
- ✅ LLM tool use with Anthropic API
- ✅ Proper async timing with audio playback
- ✅ Personality-driven agent behavior
- ✅ Real-time visual feedback on hardware
- ✅ Clean architecture with clear separation

The tools are the "cherry on top" - a rare garnish that adds personality without overwhelming the core dialogue experience.
