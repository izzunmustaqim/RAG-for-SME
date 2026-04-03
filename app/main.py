"""FastAPI Application Entry Point.

Initializes the app, mounts static files, includes all routers,
and manages startup/shutdown lifecycle events.
"""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.config import get_settings
from app.models.database import init_database, close_database
from app.api.health import router as health_router
from app.api.chat import router as chat_router
from app.api.documents import router as documents_router
from app.api.collections import router as collections_router
from app.utils import logger


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle manager — startup & shutdown events."""
    settings = get_settings()

    # -- Startup --
    logger.info("=" * 60)
    logger.info("🚀 RAG Knowledge Base starting up...")
    logger.info(f"   LLM Provider : {settings.LLM_PROVIDER}")
    logger.info(f"   Privacy Mode : {'✅ ON' if settings.is_privacy_mode else '❌ OFF'}")
    logger.info(f"   Ollama URL   : {settings.OLLAMA_BASE_URL}")
    logger.info(f"   ChromaDB     : {settings.CHROMA_HOST}:{settings.CHROMA_PORT}")
    logger.info("=" * 60)

    # Initialize database
    await init_database(settings.DATABASE_URL)
    logger.info("📦 Database initialized")

    yield

    # -- Shutdown --
    await close_database()
    logger.info("👋 RAG Knowledge Base shut down")


# =============================================================================
# Create FastAPI App
# =============================================================================

app = FastAPI(
    title="RAG Knowledge Base",
    description="Local-First Knowledge Base (RAG) for SME Operations. "
                "Chat with your internal documents securely.",
    version="1.0.0",
    lifespan=lifespan,
)

# -- Middleware --
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrictable in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -- API Routers --
app.include_router(health_router)
app.include_router(chat_router)
app.include_router(documents_router)
app.include_router(collections_router)

# -- Static Files (Frontend) --
frontend_dir = Path(__file__).parent.parent / "frontend"
if frontend_dir.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_dir)), name="static")


@app.get("/")
async def serve_frontend():
    """Serve the main frontend page."""
    index_path = frontend_dir / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    return {"message": "RAG Knowledge Base API", "docs": "/docs"}
