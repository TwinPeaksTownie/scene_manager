# 🎭 Your Custom ngrok Domains

## Your Chosen URLs

**Main Demo:**
- `https://twinpeakstownie-demo.ngrok.app`

**Hub API:**
- `https://twinpeakstownie-hub.ngrok.app`

## Next Steps

### 1. Reserve These Domains

Go to: https://dashboard.ngrok.com/cloud-edge/domains

Click "New Domain" and create:
1. **twinpeakstownie-demo**
2. **twinpeakstownie-hub**

### 2. Add Your Authtoken

```bash
# Get your token from:
open https://dashboard.ngrok.com/get-started/your-authtoken

# Edit config
nano ngrok.yml

# Replace: YOUR_NGROK_AUTHTOKEN_HERE
# With your actual token
```

### 3. Launch!

```bash
./start_demo.sh
```

Your demo will be live at:
**https://twinpeakstownie-demo.ngrok.app** 🎬

---

## Why These Names?

The configuration is already set up in:
- `ngrok.yml` (line 7 & 13)
- `start_demo.sh` (line 98 & 101)

Everything is ready - just reserve the domains and add your authtoken!

## If You Want Different Names

You can always change them:

1. Edit `ngrok.yml`:
   ```yaml
   domain: your-new-name.ngrok.app
   ```

2. Edit `start_demo.sh` (lines 98 & 101):
   ```bash
   echo -e "   ${BLUE}https://your-new-name.ngrok.app${NC}"
   ```

3. Reserve the new domains in the dashboard

---

*Your professional demo URLs are ready!* 🚀
