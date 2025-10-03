# HuggingFace Spaces Deployment Plan

## Overview
Deploy entire scene manager backend to HuggingFace Spaces (free tier). iPhone becomes just a control interface.

## Architecture
```
HuggingFace Space (always running)
├── scene_server.py (port 7860 - HF default)
├── gameboy_hub.py (port 7861)
├── agents/claude_agent.py (port 7862)
└── agents/laura_agent.py (port 7863)

iPhone App (SwiftUI)
└── Talks to HF Space URL

Gameboys (Raspberry Pi)
└── Connect to HF Space public URL
```

## Step 1: Prepare the Repository

Create these files in your scene_manager repo:

### requirements.txt
```txt
fastapi==0.104.1
uvicorn[standard]==0.24.0
websockets==12.0
httpx==0.25.1
pydantic==2.5.0
```

### Dockerfile
```dockerfile
FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Expose ports
EXPOSE 7860 7861 7862 7863

# Start all services
CMD ["sh", "-c", "python scene_server.py & python gameboy_hub.py & python agents/claude_agent.py & python agents/laura_agent.py & wait"]
```

### app.py (HF Spaces entry point)
```python
#!/usr/bin/env python3
"""
HuggingFace Spaces entry point for Scene Manager
"""
import subprocess
import sys

if __name__ == "__main__":
    # Start all services in background
    services = [
        ("Scene Server", ["python", "scene_server.py"]),
        ("Gameboy Hub", ["python", "gameboy_hub.py"]),
        ("Claude Agent", ["python", "agents/claude_agent.py"]),
        ("Laura Agent", ["python", "agents/laura_agent.py"])
    ]

    processes = []
    for name, cmd in services:
        print(f"Starting {name}...")
        p = subprocess.Popen(cmd)
        processes.append(p)

    # Wait for all to finish (they won't, this keeps container alive)
    for p in processes:
        p.wait()
```

## Step 2: Update Port Configuration

### Modify scene_server.py (bottom)
```python
if __name__ == "__main__":
    import os
    port = int(os.getenv("PORT", 7860))  # HF uses 7860 by default
    print(f"🎬 Starting Scene Server on port {port}...")
    uvicorn.run(app, host="0.0.0.0", port=port)
```

### Modify gameboy_hub.py (bottom)
```python
if __name__ == "__main__":
    import os
    port = int(os.getenv("HUB_PORT", 7861))
    print(f"🎮 Starting Gameboy Hub on port {port}...")
    uvicorn.run(app, host="0.0.0.0", port=port)
```

### Modify agent ports (claude_agent.py, laura_agent.py)
```python
# Claude: port 7862
# Laura: port 7863
if __name__ == "__main__":
    import os
    port = int(os.getenv("AGENT_PORT", 7862))  # or 7863 for Laura
    uvicorn.run(app, host="0.0.0.0", port=port)
```

### Update internal URLs
Agents need to talk to each other:

**In turn_manager.py, update agent URLs:**
```python
self.agent_service_urls = {
    "claude": "http://localhost:7862",
    "laura": "http://localhost:7863"
}
```

**In agents, update hub URL:**
```python
HUB_URL = "http://localhost:7861"
```

## Step 3: Create HuggingFace Space

1. Go to https://huggingface.co/new-space
2. Name it: `scene-manager`
3. License: Apache 2.0
4. SDK: **Docker**
5. Create Space

## Step 4: Push Code

```bash
cd /Users/lauras/Desktop/laura/scene_manager_repo/scene_manager

# Initialize git if not already
git init
git add .
git commit -m "Initial scene manager deployment"

# Add HF remote (get URL from your space)
git remote add hf https://huggingface.co/spaces/YOUR_USERNAME/scene-manager
git push hf main
```

## Step 5: Set Environment Variables

In your HF Space settings, add:
```
ANTHROPIC_API_KEY=sk-ant-api...
PORT=7860
HUB_PORT=7861
```

## Step 6: Update Gameboy Configs

On each Raspberry Pi, update the hub URL:

```python
# In gameboy_receiver_v8.py and laura_gameboy.py:
HUB_URL = 'wss://YOUR_USERNAME-scene-manager.hf.space/ws'
```

## Step 7: iPhone App (Simple Version)

SwiftUI App that just hits the HF Space API:

```swift
import SwiftUI

struct ContentView: View {
    let baseURL = "https://YOUR_USERNAME-scene-manager.hf.space"

    func startScene() {
        let url = URL(string: "\(baseURL):7860/scene/start")!
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")

        let body: [String: Any] = [
            "topic": "Laura is testing her new tools on Claude",
            "participants": ["claude", "laura"],
            "intensity": "medium"
        ]
        request.httpBody = try? JSONSerialization.data(withJSONObject: body)

        URLSession.shared.dataTask(with: request).resume()
    }

    var body: some View {
        VStack {
            Button("Start Scene") {
                startScene()
            }
            .buttonStyle(.borderedProminent)
        }
    }
}
```

## Limitations & Fixes

### HF Spaces free tier:
- Sleeps after 48hrs inactivity
- Limited to 16GB RAM
- Public by default (can make private with Pro)

### Workarounds:
- Add health check endpoint
- Use GitHub Actions to ping it daily
- Or just accept it sleeps (wakes in ~30 seconds on first request)

### Alternative Platforms
- **Railway** ($5/month) - easier multi-service deployment
- **Render** (free tier) - better for multiple services
- **Fly.io** (free tier) - good for WebSocket apps

## Testing Checklist

- [ ] All services start on correct ports
- [ ] Scene server responds to health check
- [ ] Gameboy hub accepts WebSocket connections
- [ ] Agent services can call Anthropic API
- [ ] Gameboys can connect from external network
- [ ] iPhone app can start/stop scenes

## Troubleshooting

**Services not starting?**
- Check logs in HF Space dashboard
- Verify all environment variables are set
- Make sure requirements.txt includes all dependencies

**WebSocket connection fails?**
- HF Spaces may have WebSocket limitations
- Consider switching to Railway or Render for production

**API rate limits?**
- Add retry logic in agents
- Implement request queuing
- Consider caching responses
