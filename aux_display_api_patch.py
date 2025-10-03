#!/usr/bin/env python3
"""
Patch to add to run.py for auxiliary display API control
Add this method to PiMCPClient class and register the route in start_tts_server()
"""

# ADD THIS METHOD TO PiMCPClient CLASS:
async def handle_display_update(self, request):
    """API endpoint to update display from external services (gameboy_hub)"""
    try:
        data = await request.json()
        state = data.get('state', 'idle')
        mood = data.get('mood')
        text = data.get('text')

        print(f"[API] Display update request: state={state}, mood={mood}")

        # Update display
        await self.display_manager.update_display(state, mood=mood, text=text)

        return web.json_response({
            "status": "success",
            "state": state,
            "mood": mood
        })
    except Exception as e:
        print(f"[API Error] Display update failed: {e}")
        return web.json_response({
            "status": "error",
            "error": str(e)
        }, status=500)


# MODIFY start_tts_server() METHOD TO ADD ROUTE:
# Change line 545-546 from:
#     app.router.add_post('/tts/conversation', self.handle_tts_conversation)
#     app.router.add_post('/tts/working', self.handle_tts_working)
# To:
#     app.router.add_post('/tts/conversation', self.handle_tts_conversation)
#     app.router.add_post('/tts/working', self.handle_tts_working)
#     app.router.add_post('/display/update', self.handle_display_update)  # NEW

# ENABLE TTS SERVER by uncommenting line 564:
# Change:
#     # tts_server = await self.start_tts_server()
# To:
#     tts_server = await self.start_tts_server()
