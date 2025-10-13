# 🎭 BattleBots AI Theater - ngrok Hobby Plan Setup

> Professional demo hosting with custom domains and no interstitial pages

## Quick Start (3 Steps)

### 1️⃣ Configure ngrok

```bash
# Edit ngrok.yml and add your authtoken
nano ngrok.yml
# Replace: YOUR_NGROK_AUTHTOKEN_HERE
# Get token from: https://dashboard.ngrok.com/get-started/your-authtoken
```

### 2️⃣ Reserve Domains

Go to https://dashboard.ngrok.com/cloud-edge/domains and create:
- `battlebots-demo` → https://battlebots-demo.ngrok.app
- `battlebots-hub` → https://battlebots-hub.ngrok.app

### 3️⃣ Start Demo

```bash
./start_demo.sh
```

**Done!** Your demo is live at https://battlebots-demo.ngrok.app

## What's Included

### Scripts

| Script | Purpose |
|--------|---------|
| `start_demo.sh` | Launch all services + ngrok tunnels |
| `stop_demo.sh` | Clean shutdown of all services |
| `check_usage.sh` | Monitor bandwidth and request usage |

### Configuration

- `ngrok.yml` - ngrok tunnel configuration
- `NGROK_SETUP.md` - Full setup documentation
- `DEMO_ARCHITECTURE.md` - System architecture + Mermaid diagram

## Architecture Overview

```
User Browser (ngrok URL)
    ↓
scene_server.py :7860 (FastAPI + WebSocket)
    ↓
Turn Manager → Director Agent → Agents (Claude + Laura)
    ↓
gameboy_hub.py :7861 (WebSocket Hub + Tool Execution)
    ↓
theater.js Frontend (Canvas rendering + TTS playback)
```

## Key Features

✅ **Custom Domains**: Professional URLs with your brand  
✅ **No Interstitial Pages**: Direct access for viewers  
✅ **3 Concurrent Endpoints**: 2 active, 1 spare  
✅ **Multi-Agent Orchestration**: Director + Laura + Claude  
✅ **Tool Use Architecture**: Laura manipulates Claude's display  
✅ **N+2 Buffering**: Smooth playback without delays  
✅ **WebSocket Coordination**: Real-time star manipulation  

## Usage Limits (Hobby Plan)

| Resource | Limit | Estimated Capacity |
|----------|-------|--------------------|
| Monthly Cost | $10 flat | No overages |
| Bandwidth | 5GB | ~16,000 scenes |
| HTTP Requests | 100k | **~3,000 scenes** |
| Concurrent Endpoints | 3 | Using 2 |

**HTTP requests are your real limit** - monitor with `./check_usage.sh`

## Monitoring

```bash
# Check current session stats
./check_usage.sh

# View traffic in real-time
open http://localhost:4040

# Check monthly usage
open https://dashboard.ngrok.com/usage
```

## Troubleshooting

### ngrok won't start
```bash
# Check if already running
pgrep -f ngrok

# Kill existing instance
./stop_demo.sh

# Try again
./start_demo.sh
```

### Can't access demo
1. Check services: `ps aux | grep -E "scene_server|gameboy_hub"`
2. View logs: `tail -f logs/*.log`
3. Check domains: https://dashboard.ngrok.com/cloud-edge/domains

### Services crashed
```bash
# View error logs
cat logs/scene_server.log
cat logs/gameboy_hub.log

# Restart
./stop_demo.sh && ./start_demo.sh
```

## Production Tips

### Demo Day Checklist

- [ ] Start services 5 minutes early
- [ ] Check usage limits: `./check_usage.sh`
- [ ] Open ngrok inspector: http://localhost:4040
- [ ] Test one full scene end-to-end
- [ ] Have backup Free tier URLs ready

### Bandwidth Optimization

If approaching limits:
1. Reduce max_turns (shorter scenes)
2. Limit concurrent viewers
3. Disable ngrok inspector (`inspect: false`)
4. Pre-cache TTS audio for common phrases

## Documentation

| Document | Contents |
|----------|----------|
| `NGROK_SETUP.md` | Complete ngrok configuration guide |
| `DEMO_ARCHITECTURE.md` | System architecture + Mermaid diagram |
| `LAURA_TOOLS.md` | Tool system documentation |
| `CLAUDE.md` | Technical reference |

## Support

- **ngrok Issues**: https://ngrok.com/docs
- **Dashboard**: https://dashboard.ngrok.com
- **Demo Issues**: (your repo here)

---

## Next Steps

1. **Configure**: Edit `ngrok.yml` with your authtoken
2. **Reserve Domains**: Create `battlebots-demo` and `battlebots-hub`
3. **Launch**: Run `./start_demo.sh`
4. **Monitor**: Use `./check_usage.sh` to track usage
5. **Share**: Send https://battlebots-demo.ngrok.app to viewers

**Ready to impress!** 🚀

---

*Powered by ngrok Hobby Plan • Anthropic Claude API • ElevenLabs TTS*
