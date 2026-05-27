"""
FastAPI application entry point.
Sets up CORS, initializes the RAG pipeline and decision engine,
and mounts all routes.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.api.routes import router
from app.services.rag_pipeline import RAGPipeline
from app.services.decision_engine import DecisionEngine
from app.utils.cache import QueryCache
from app.utils.logger import setup_logger, get_logger

logger = get_logger("main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize services on startup, clean up on shutdown."""
    setup_logger(level=settings.LOG_LEVEL)
    logger.info("Starting Financial Decision Assistant...")

    # Initialize RAG pipeline
    rag = RAGPipeline(
        knowledge_base_path=settings.KNOWLEDGE_BASE_PATH,
        embedding_model=settings.EMBEDDING_MODEL,
    )
    rag.initialize()

    # Initialize decision engine
    engine = DecisionEngine(rag_pipeline=rag)

    # Initialize cache
    cache = QueryCache(
        max_size=settings.CACHE_MAX_SIZE,
        ttl_seconds=settings.CACHE_TTL_SECONDS,
    )

    # Attach to app state
    app.state.rag = rag
    app.state.decision_engine = engine
    app.state.cache = cache

    logger.info("All systems ready")
    yield

    # Cleanup
    logger.info("Shutting down...")
    cache.clear()


app = FastAPI(
    title="Financial Decision Assistant",
    description="AI-powered financial decision support using RAG and rule-based reasoning",
    version="1.0.0",
    lifespan=lifespan,
    root_path_in_servers=False,
)

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount routes
app.include_router(router, prefix="/api")
