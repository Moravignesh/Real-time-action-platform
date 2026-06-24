import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.db.database import create_tables
from app.db.redis import get_redis, close_redis
from app.api.v1.router import api_router
from app.websockets.auction_ws import auction_websocket_endpoint
from app.services.scheduler import start_scheduler, stop_scheduler

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    logger.info("Starting up Auction Platform...")

    # Create database tables
    await create_tables()
    logger.info("Database tables ready.")

    # Initialize Redis
    try:
        redis = await get_redis()
        await redis.ping()
        logger.info("Redis connected.")
    except Exception as e:
        logger.warning(f"Redis not available: {e}. Running without cache.")

    # Start background scheduler
    start_scheduler()

    yield

    # Shutdown
    logger.info("Shutting down...")
    stop_scheduler()
    await close_redis()


app = FastAPI(
    title=settings.APP_NAME,
    description="""
## Real-Time Auction Platform API

A complete auction platform with:
- **JWT Authentication** with role-based access (Admin/User)
- **Real-Time Bidding** via WebSockets
- **Auto Bidding** system
- **Auction lifecycle** management (draft → active → completed/cancelled)
- **Analytics Dashboard** for admins


```
    """,
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# REST API routes
app.include_router(api_router, prefix="/api/v1")

# WebSocket route
@app.websocket("/ws/auction/{auction_id}")
async def websocket_endpoint(websocket: WebSocket, auction_id: str):
    await auction_websocket_endpoint(websocket, auction_id)


@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "healthy", "app": settings.APP_NAME}


@app.get("/", tags=["Root"])
async def root():
    return {
        "message": "Welcome to the Real-Time Auction Platform",
        "docs": "/docs",
        "redoc": "/redoc",
        "health": "/health",
        "websocket": "ws://localhost:8000/ws/auction/{auction_id}?token=<JWT>",
    }