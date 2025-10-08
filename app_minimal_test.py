#!/usr/bin/env python3
"""Minimal test - does FastAPI work at all on HuggingFace?"""

import os
import uvicorn
from fastapi import FastAPI
from fastapi.responses import JSONResponse

app = FastAPI()

@app.get("/")
async def root():
    return JSONResponse({"status": "working", "message": "Minimal test successful"})

@app.get("/health")
async def health():
    return JSONResponse({"status": "healthy"})

if __name__ == "__main__":
    port = int(os.getenv("PORT", 7860))
    print(f"Starting minimal test on port {port}")
    uvicorn.run(app, host="0.0.0.0", port=port)
