# 🚀 BattleBots Demo - Setup Checklist

## Prerequisites

- [x] ngrok Hobby plan active ($10/month)
- [ ] ngrok authtoken ready
- [ ] Custom domains reserved
- [ ] API keys configured (Claude, Laura, Director, ElevenLabs)

## Setup Steps

### Step 1: Configure ngrok

```bash
cd /Users/lauras/Desktop/laura/scene_manager_repo/hf_clean

# Get your authtoken from:
open https://dashboard.ngrok.com/get-started/your-authtoken

# Edit config
nano ngrok.yml
# Replace: YOUR_NGROK_AUTHTOKEN_HERE with your actual token
```

**✅ Checklist:**
- [ ] Copied authtoken
- [ ] Updated ngrok.yml
- [ ] Saved file

### Step 2: Reserve Custom Domains

```bash
# Go to ngrok dashboard
open https://dashboard.ngrok.com/cloud-edge/domains
```

**Create these domains:**
- [ ] `battlebots-demo` (for scene_server)
- [ ] `battlebots-hub` (for gameboy_hub)

Your URLs will be:
- https://battlebots-demo.ngrok.app
- https://battlebots-hub.ngrok.app

### Step 3: Test Configuration

```bash
# Test ngrok config
ngrok config check --config ngrok.yml

# Should output: "Valid configuration file"
```

**✅ Checklist:**
- [ ] Config validation passed
- [ ] No errors shown

### Step 4: Launch Demo

```bash
# Start everything
./start_demo.sh
```

**You should see:**
```
╔════════════════════════════════════════════════════════╗
║        BattleBots AI Theater - Demo Launcher          ║
╚════════════════════════════════════════════════════════╝

🚀 Starting services...

▶ Starting Scene Server (port 7860)...
   PID: 12345
▶ Starting Gameboy Hub (port 7861)...
   PID: 12346
✅ Services started successfully

🌐 Starting ngrok tunnels...
   PID: 12347
✅ ngrok tunnels started

╔════════════════════════════════════════════════════════╗
║                  🎭 DEMO URLS                          ║
╚════════════════════════════════════════════════════════╝

🎬 Scene Server:
   https://battlebots-demo.ngrok.app

🎮 Gameboy Hub:
   https://battlebots-hub.ngrok.app

🔍 ngrok Inspector:
   http://localhost:4040
```

**✅ Checklist:**
- [ ] Scene Server started (PID shown)
- [ ] Gameboy Hub started (PID shown)
- [ ] ngrok tunnels started (PID shown)
- [ ] Demo URLs displayed

### Step 5: Verify Demo

```bash
# Open main demo in browser
open https://battlebots-demo.ngrok.app

# Open ngrok inspector
open http://localhost:4040
```

**Test the interface:**
- [ ] Page loads without interstitial warning
- [ ] Claude canvas visible (black with orange star)
- [ ] Laura canvas visible (black, will show sprites)
- [ ] "Enable Audio" button works
- [ ] "Start Scene" button enabled after audio

**Run a test scene:**
- [ ] Enter a topic
- [ ] Click "Start Scene"
- [ ] Audio plays
- [ ] Star bounces
- [ ] Laura sprites appear
- [ ] Dialogue displays
- [ ] Scene completes

### Step 6: Monitor Usage

```bash
# Check current session stats
./check_usage.sh
```

**Should show:**
- [ ] Active tunnel count (2/3)
- [ ] Endpoint URLs
- [ ] HTTP request count
- [ ] Usage percentage

## Troubleshooting

### Problem: ngrok won't start

**Error**: `authtoken not found`
```bash
# Solution: Edit ngrok.yml
nano ngrok.yml
# Add your authtoken
```

**Error**: `tunnel already exists`
```bash
# Solution: Stop existing instance
./stop_demo.sh
# Try again
./start_demo.sh
```

**Error**: `domain not found`
```bash
# Solution: Reserve domains
open https://dashboard.ngrok.com/cloud-edge/domains
# Create: battlebots-demo, battlebots-hub
```

### Problem: Services won't start

```bash
# Check logs
tail -f logs/scene_server.log
tail -f logs/gameboy_hub.log

# Common issues:
# - Missing API keys (check scene_manager_secrets.py)
# - Port already in use (kill existing processes)
# - Missing dependencies (pip install -r requirements.txt)
```

### Problem: Demo not accessible

```bash
# 1. Check services running
ps aux | grep -E "scene_server|gameboy_hub|ngrok"

# 2. Check ngrok inspector
open http://localhost:4040

# 3. Verify domains
open https://dashboard.ngrok.com/cloud-edge/domains

# 4. Restart everything
./stop_demo.sh && ./start_demo.sh
```

## Usage Monitoring

### Check Usage Regularly

```bash
# During demo
./check_usage.sh

# After demo
open https://dashboard.ngrok.com/usage
```

### Hobby Plan Limits

| Resource | Limit | Monitor |
|----------|-------|---------|
| Bandwidth | 5GB/month | Dashboard |
| HTTP Requests | 100k/month | `check_usage.sh` |
| Endpoints | 3 concurrent | Dashboard |

**Key Metric**: HTTP requests are your real limit (~3,000 scenes max)

## Shutdown

```bash
# Clean shutdown
./stop_demo.sh

# Or Ctrl+C if start_demo.sh is still running
```

## Next Demo Session

```bash
# Just run this:
./start_demo.sh

# Your domains and config are already set up!
```

## Quick Reference

| Action | Command |
|--------|---------|
| Start demo | `./start_demo.sh` |
| Stop demo | `./stop_demo.sh` |
| Check usage | `./check_usage.sh` |
| View logs | `tail -f logs/*.log` |
| Inspector | `open http://localhost:4040` |
| Dashboard | `open https://dashboard.ngrok.com` |

## Files Created

- `ngrok.yml` - ngrok configuration
- `start_demo.sh` - Launch script
- `stop_demo.sh` - Shutdown script
- `check_usage.sh` - Usage monitor
- `NGROK_SETUP.md` - Full documentation
- `DEMO_ARCHITECTURE.md` - System diagram
- `README_NGROK.md` - Quick start guide
- `SETUP_CHECKLIST.md` - This file

---

**Ready to launch!** 🎭🚀

Need help? Check:
- Full docs: `NGROK_SETUP.md`
- Architecture: `DEMO_ARCHITECTURE.md`
- Quick start: `README_NGROK.md`
