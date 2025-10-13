# 🎭 BattleBots Desktop Applet

A simple macOS desktop application for launching and managing the BattleBots AI Theater demo.

## Features

- **One-Click Launch**: Start all services (scene_server, claude_agent, laura_agent, ngrok) with a single button
- **Status Monitoring**: Real-time status indicators for each service
- **Easy Access**: Quick "Open in Browser" button to launch the web interface
- **Clean Shutdown**: Stop all services cleanly when you're done
- **Dark Theme**: Easy on the eyes

## Installation

### Prerequisites

Make sure PyQt5 is installed:

```bash
source /Users/lauras/Desktop/laura/venv/bin/activate
pip install -r requirements.txt
```

## How to Launch

### Method 1: Double-Click Launcher (Easiest)

1. Navigate to `/Users/lauras/Desktop/laura/scene_manager_repo/hf_clean/`
2. Double-click `LAUNCH_APPLET.command`
3. The applet window will appear

### Method 2: Command Line

```bash
cd /Users/lauras/Desktop/laura/scene_manager_repo/hf_clean
source /Users/lauras/Desktop/laura/venv/bin/activate
python desktop_applet.py
```

## Using the Applet

### Starting the Demo

1. Click the **"▶ Start Demo"** button
2. Wait for all services to start (status indicators will turn green)
3. Once the URL appears at the bottom, click **"🌐 Open in Browser"**
4. The demo interface will open in your default web browser

### What Gets Started

- **Scene Server** (port 7860) - Main web interface and WebSocket server
- **Claude Agent** (port 8001) - Claude's AI personality and dialogue generation
- **Laura Agent** (port 8002) - Laura's AI personality with tool access
- **ngrok** - Public tunnel for sharing the demo

### Stopping the Demo

1. Click the **"⏹ Stop Demo"** button
2. All services will be cleanly shut down
3. Closing the applet window also stops all services automatically

## Status Indicators

- 🟢 **Green** = Service is running
- 🔴 **Red** = Service is stopped

The applet checks service status every 2 seconds and updates the display.

## Comparison: Desktop Applet vs Command Line

### Desktop Applet (`desktop_applet.py`)
✅ Visual interface with status indicators
✅ One-click start/stop
✅ Auto-opens browser with correct URL
✅ Real-time service monitoring
✅ Clean shutdown on close
❌ Uses random ngrok URL (free tier)

### ngrok Setup (`start_demo.sh`)
✅ Custom domain (twinpeakstownie-demo.ngrok.app)
✅ Professional URL you can share
✅ No interstitial "visit site" warning
✅ Better for demos and presentations
❌ Command-line only
❌ Requires ngrok Hobby plan ($10/month)

## Tips

- **First Time Users**: Start with the desktop applet to test everything works
- **Demos/Sharing**: Use `./start_demo.sh` for your custom ngrok domain
- **Development**: Use the applet for quick testing and iteration
- **Logs**: All service logs are saved to `logs/` directory

## Troubleshooting

### Applet won't start
```bash
# Make sure PyQt5 is installed
source /Users/lauras/Desktop/laura/venv/bin/activate
pip install PyQt5 requests
```

### Services won't start
- Check that ports 7860, 8001, 8002 aren't already in use
- Check `logs/` directory for error messages
- Try stopping all services first: `pkill -f 'python.*scene_server'`

### Can't get ngrok URL
- Make sure ngrok is installed: `brew install ngrok`
- Check ngrok inspector at http://localhost:4040

### Browser button does nothing
- Make sure services are fully started (all status indicators green)
- Wait a few seconds after clicking "Start Demo"
- Try opening http://localhost:7860/static/index.html manually

## What's Different from `start_self_host_demo.sh`?

The desktop applet provides the same functionality as `start_self_host_demo.sh` but with a GUI:

| Feature | Desktop Applet | start_self_host_demo.sh |
|---------|---------------|------------------------|
| Interface | GUI window | Command line |
| Status monitoring | Real-time visual | Terminal output only |
| URL access | Click button | Copy from terminal |
| Shutdown | Click button or close window | Ctrl+C |
| ngrok URL | Random (free tier) | Random (free tier) |
| Best for | Quick testing | Background running |

For custom domains, use `./start_demo.sh` instead (requires ngrok Hobby plan).

---

**Pro Tip**: Keep the applet open while using the demo. When you're done, just close the window and all services stop automatically!
