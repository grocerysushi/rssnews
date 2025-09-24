from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from .config import settings
from .api.v1 import feeds, sources, health, search


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    yield
    # Shutdown


app = FastAPI(
    title="RSS News Aggregation API",
    description="A high-performance RSS feed aggregator with caching and real-time updates",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(
    feeds.router,
    prefix="/v1",
    tags=["feeds"]
)

app.include_router(
    sources.router,
    prefix="/v1",
    tags=["sources"]
)

app.include_router(
    health.router,
    prefix="/v1",
    tags=["health"]
)

app.include_router(
    search.router,
    prefix="/v1",
    tags=["search"]
)


@app.get("/")
async def root():
    return {
        "message": "RSS News Aggregation API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/v1/health"
    }


@app.get("/v1")
async def api_info():
    return {
        "version": "1.0.0",
        "endpoints": {
            "feeds": "/v1/feeds",
            "sources": "/v1/sources",
            "categories": "/v1/categories",
            "trending": "/v1/trending",
            "search": "/v1/search",
            "health": "/v1/health"
        }
    }