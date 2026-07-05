"""Mnemosyne FastAPI application."""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import time

from api.routes import concepts, interactions, decay, graph, revision, auth, health
from config import settings

try:
    import structlog
    logger = structlog.get_logger()
except ImportError:
    import logging
    logger = logging.getLogger("mnemosyne")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    logger.info("Starting Mnemosyne API")
    yield
    logger.info("Shutting down Mnemosyne API")


app = FastAPI(
    title="Mnemosyne API",
    description="Knowledge Decay Clock - Spaced repetition with decay modeling",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.debug else ["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
app.include_router(health.router, prefix="/health", tags=["Health"])
app.include_router(auth.router, prefix="/auth", tags=["Auth"])
app.include_router(concepts.router, prefix="/concepts", tags=["Concepts"])
app.include_router(interactions.router, prefix="/interactions", tags=["Interactions"])
app.include_router(decay.router, prefix="/decay", tags=["Decay"])
app.include_router(graph.router, prefix="/graph", tags=["Graph"])
app.include_router(revision.router, prefix="/revision", tags=["Revision"])


@app.get("/")
async def root():
    """Root endpoint."""
    return {"message": "Mnemosyne Knowledge Decay Clock API", "version": "0.1.0"}
