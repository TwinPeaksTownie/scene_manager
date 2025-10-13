# ngrok Hobby Plan Setup for BattleBots Demo

## Overview

This setup uses your ngrok Hobby plan ($10/month) to expose the BattleBots AI Theater demo with custom domains and professional URLs.

## What You Get with Hobby Plan

- ✅ **$10 monthly credit** (vs $5 one-time on Free)
- ✅ **3 concurrent endpoints** (vs 1 on Free)
- ✅ **5GB bandwidth** per month
- ✅ **100k HTTP/S requests** per month
- ✅ **Custom ngrok domains** (battlebots-demo.ngrok.app, etc.)
- ✅ **No interstitial warning pages** (professional!)
- ✅ **1 team member** included

## Quick Start

### 1. Get Your ngrok Authtoken

1. Visit https://dashboard.ngrok.com/get-started/your-authtoken
2. Copy your authtoken
3. Edit `ngrok.yml` and replace `YOUR_NGROK_AUTHTOKEN_HERE` with your token

### 2. Reserve Custom Domains (One-Time Setup)

You need to reserve your custom domains in the ngrok dashboard:

1. Go to https://dashboard.ngrok.com/cloud-edge/domains
2. Click "New Domain"
3. Create these domains:
   - `battlebots-demo` (for scene_server on :7860)
   - `battlebots-hub` (for gameboy_hub on :7861)

Your full URLs will be:
- `https://battlebots-demo.ngrok.app`
- `https://battlebots-hub.ngrok.app`

### 3. Start the Demo

```bash
cd /Users/lauras/Desktop/laura/scene_manager_repo/hf_clean
./start_demo.sh
```

This will:
1. Start scene_server.py on port 7860
2. Start gameboy_hub.py on port 7861
3. Launch ngrok tunnels with your custom domains
4. Display your demo URLs

### 4. Access Your Demo

Open in browser:
- **Main Demo**: https://battlebots-demo.ngrok.app
- **Hub API**: https://battlebots-hub.ngrok.app
- **ngrok Inspector**: http://localhost:4040

## Scripts

### `start_demo.sh`
Starts all services and ngrok tunnels. Includes:
- Service health checks
- Pretty output with colors
- Automatic cleanup on Ctrl+C
- Log file generation

### `stop_demo.sh`
Stops all running services cleanly.

### `check_usage.sh`
Monitor your ngrok usage:
- Active tunnel count
- HTTP request count (session)
- Percentage of monthly limits
- Bandwidth estimates

Run it anytime:
```bash
./check_usage.sh
```

## Configuration

### ngrok.yml

The main configuration file for ngrok tunnels:

```yaml
version: "2"
authtoken: YOUR_AUTHTOKEN_HERE
tunnels:
  scene-server:
    proto: http
    addr: 7860
    domain: battlebots-demo.ngrok.app
    inspect: true

  gameboy-hub:
    proto: http
    addr: 7861
    domain: battlebots-hub.ngrok.app
    inspect: true
```

**inspect: true** enables the ngrok web inspector at http://localhost:4040

## Usage Limits & Monitoring

### Hobby Plan Limits

| Resource | Limit | Estimated Demo Capacity |
|----------|-------|-------------------------|
| Bandwidth | 5GB/month | ~16,000 scenes @ 300KB each |
| HTTP Requests | 100k/month | **Your real limit** |
| Endpoints | 3 concurrent | Using 2, have 1 spare |

### What Counts as HTTP Requests?

✅ **Counts towards limit:**
- Page loads (HTML, JS, CSS)
- TTS API calls (`/api/tts`)
- Scene control API (`/scene/start`, `/scene/stop`)
- Status checks (`/scene/status`)
- Tool triggers (`/api/manipulate_star`)

❌ **Does NOT count:**
- WebSocket messages (dialogue, playback_complete)
- ngrok inspector page views

### Typical Scene Breakdown

A 6-turn scene with 2 viewers:

| Action | HTTP Requests |
|--------|---------------|
| Page load (2 viewers) | ~20 requests |
| 6 TTS generations | 6 requests |
| Scene start/stop | 2 requests |
| Status checks | ~5 requests |
| **Total** | **~33 requests** |

**Result**: You can run ~3,000 scenes/month before hitting HTTP limit.

### Monitor Usage

```bash
# Check current session stats
./check_usage.sh

# Check full monthly usage
open https://dashboard.ngrok.com/usage
```

## Troubleshooting

### ngrok won't start

**Error**: `authtoken not found`
- **Fix**: Edit `ngrok.yml` and add your authtoken

**Error**: `tunnel already exists`
- **Fix**: You already have ngrok running. Run `./stop_demo.sh` first

**Error**: `domain not found`
- **Fix**: Reserve your domains at https://dashboard.ngrok.com/cloud-edge/domains

### Services won't start

Check the logs:
```bash
# Scene server logs
tail -f logs/scene_server.log

# Gameboy hub logs  
tail -f logs/gameboy_hub.log

# ngrok logs
tail -f logs/ngrok.log
```

### Can't connect to demo

1. Check if services are running:
   ```bash
   ps aux | grep -E "scene_server|gameboy_hub|ngrok"
   ```

2. Check ngrok inspector for errors:
   ```bash
   open http://localhost:4040
   ```

3. Verify custom domains are reserved:
   ```bash
   open https://dashboard.ngrok.com/cloud-edge/domains
   ```

## Production Tips

### For Demo Day

1. **Start services 5 minutes early** to verify everything works
2. **Check usage limits** before starting: `./check_usage.sh`
3. **Keep ngrok inspector open** (http://localhost:4040) to monitor traffic
4. **Have backup plan**: Free tier URLs in case custom domains fail

### Bandwidth Optimization

If you're approaching limits:

1. **Reduce TTS caching**: ElevenLabs already caches, so repeated phrases are free
2. **Limit max_turns**: Shorter scenes = less bandwidth
3. **Compress images**: Laura's sprites could be optimized
4. **Disable inspector**: Set `inspect: false` in ngrok.yml (saves requests)

### Cost Management

- **Hobby plan is flat $10/month** - no overages
- If you hit limits, service continues but may be throttled
- Monitor usage weekly: https://dashboard.ngrok.com/usage
- Free tier fallback: Remove `domain:` lines from ngrok.yml to use random URLs

## Advanced: Third Tunnel

If you want to add a third service (docs, landing page, etc.):

1. Edit `ngrok.yml`:
   ```yaml
   docs:
     proto: http
     addr: 8080
     domain: battlebots-docs.ngrok.app
     inspect: true
   ```

2. Reserve `battlebots-docs` domain in ngrok dashboard

3. Start your service on port 8080

4. Restart ngrok: `./stop_demo.sh && ./start_demo.sh`

## Support

- **ngrok Documentation**: https://ngrok.com/docs
- **ngrok Dashboard**: https://dashboard.ngrok.com
- **BattleBots Demo Issues**: (your repo here)

---

*Last updated: October 2025 - Hobby Plan Setup*
