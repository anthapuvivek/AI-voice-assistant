"""
main.py
-------
Entry point of the FastAPI backend. Run it with:

    python -m uvicorn main:app --reload

Responsibilities:
1. Configure logging.
2. Create required folders.
3. Configure FastAPI.
4. Configure CORS.
5. Serve static files (favicon).
6. Register routers.
7. Expose health check endpoint.
"""

import logging
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

# Load configuration
from config import UPLOAD_DIR, CHROMA_DIR, FRONTEND_ORIGIN
from routes import chat, upload, admin, voice
from database import init_db

# -------------------------------------------------------
# Logging Configuration
# -------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

logger = logging.getLogger("main")

# -------------------------------------------------------
# Create required directories
# -------------------------------------------------------
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(CHROMA_DIR, exist_ok=True)
os.makedirs("static", exist_ok=True)

# Initialize SQL database tables
init_db()

# -------------------------------------------------------
# FastAPI App
# -------------------------------------------------------
app = FastAPI(
    title="AI Voice Assistant Backend",
    description="FastAPI backend powering chat, PDF upload, and RAG over Ollama + ChromaDB",
    version="1.0.0",
)

# -------------------------------------------------------
# Serve Static Files
# -------------------------------------------------------
app.mount("/static", StaticFiles(directory="static"), name="static")

# -------------------------------------------------------
# CORS
# -------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        FRONTEND_ORIGIN,
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------------------------------------------------------
# Routers
# -------------------------------------------------------
app.include_router(chat.router, prefix="/chat", tags=["Chat"])
app.include_router(upload.router, prefix="/upload", tags=["Upload"])
app.include_router(admin.router, prefix="/admin", tags=["Admin"])
app.include_router(voice.router, prefix="/voice", tags=["Voice"])

# -------------------------------------------------------
# Health Check
# -------------------------------------------------------
@app.get("/")
def health_check():
    logger.info("Health check called")
    return {
        "status": "ok",
        "message": "AI Voice Assistant backend is running"
    }

# -------------------------------------------------------
# Favicon
# -------------------------------------------------------
@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    favicon_path = "static/favicon.ico"

    if os.path.exists(favicon_path):
        return FileResponse(favicon_path)

    # If favicon doesn't exist, return 204 (No Content)
    from fastapi import Response
    return Response(status_code=204)