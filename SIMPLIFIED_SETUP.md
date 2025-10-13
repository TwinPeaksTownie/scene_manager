# 🎭 Simplified Web-Only Demo Setup

## What We Just Did

**Simplified to ONE public URL** - gameboy hub runs locally, you'll add it later when ready for hardware.

## Your Setup:

### Public (Internet-Accessible):
- ✅ **https://twinpeakstownie-demo.ngrok.app** - Your main demo

### Local (Localhost Only):
- ✅ **http://localhost:7860** - scene_server.py
- ✅ **http://localhost:7861** - gameboy_hub.py (runs but not public)
- ✅ **http://localhost:4040** - ngrok inspector

## What You Need to Do:

### 1. Reserve ONE Domain
Go to: https://dashboard.ngrok.com/cloud-edge/domains

Click "New Domain" and create:
- **twinpeakstownie-demo**

(You already did this! That `rd_33wKS...` code confirms it)

### 2. Test the Setup

```bash
cd /Users/lauras/Desktop/laura/scene_manager_repo/hf_clean
./start_demo.sh
```

**What will happen:**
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

🎬 Your Demo (Public):
   https://twinpeakstownie-demo.ngrok.app

🎮 Gameboy Hub (Local Only):
   http://localhost:7861
   (Not exposed to internet - for hardware later)

🔍 ngrok Inspector:
   http://localhost:4040
```

### 3. Open Your Demo

```bash
open https://twinpeakstownie-demo.ngrok.app
```

You should see your BattleBots interface!

## How It Works (Simple):

```
Internet User
    ↓
https://twinpeakstownie-demo.ngrok.app (public)
    ↓
ngrok tunnel
    ↓
Your Laptop - scene_server.py:7860
    ↓
Your Laptop - gameboy_hub.py:7861 (local only)
    ↓
theater.js frontend renders in user's browser
```

## When You're Ready for Hardware:

1. Edit `ngrok.yml` - uncomment the gameboy-hub section (lines 11-15)
2. Reserve second domain: `twinpeakstownie-hub`
3. Restart: `./stop_demo.sh && ./start_demo.sh`

Your Raspberry Pi gameboys will then be able to connect remotely!

## What You Get Now:

✅ **One public URL** - easy to share  
✅ **No hardware complexity** - pure web demo  
✅ **Everything still works** - hub runs locally  
✅ **Add hardware later** - just uncomment config  

## Quick Commands:

```bash
# Start demo
./start_demo.sh

# Stop demo
./stop_demo.sh

# Check usage
./check_usage.sh
```

---

**Ready to test?** Run `./start_demo.sh` and open your public URL!
