# Quick script to copy distribute_dialogue logic to scene_server
import json

# Read gameboy_hub dialogue distribution (lines 133-244)
with open('gameboy_hub.py', 'r') as f:
    gameboy_lines = f.readlines()

# Extract the distribute_dialogue function and DialoguePayload class
dialogue_endpoint = ''.join(gameboy_lines[132:244])

print("Extracted dialogue distribution endpoint:")
print(dialogue_endpoint[:500])
