from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os

app = FastAPI()

# Get the base directory of the script
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Define the path to the static directory
STATIC_DIR = os.path.join(BASE_DIR, "static")

# 1. Mount the static directory to serve JS, CSS, etc.
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# 2. Mount the 'agents' directory to ensure image sprites can be served
app.mount("/agents", StaticFiles(directory=os.path.join(BASE_DIR, "agents")), name="agents")

# 3. Serve the main index.html file at the root URL
@app.get("/")
async def root():
    return FileResponse(os.path.join(STATIC_DIR, 'index.html'))

# 4. Add a health check endpoint for debugging
@app.get("/health")
async def health():
    return {"status": "ok"}
