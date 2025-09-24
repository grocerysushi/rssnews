from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from datetime import datetime

from ...api.deps import get_db
from ...services.cache import cache
from ...models.source import Source
from ...models.article import Article

router = APIRouter()


@router.get("/health")
async def health_check(db: Session = Depends(get_db)):
    health_status = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "services": {}
    }

    # Check database connection
    try:
        db.execute(text("SELECT 1"))
        health_status["services"]["database"] = {
            "status": "healthy",
            "message": "Connection successful"
        }
    except Exception as e:
        health_status["services"]["database"] = {
            "status": "unhealthy",
            "message": f"Connection failed: {str(e)}"
        }
        health_status["status"] = "unhealthy"

    # Check Redis connection
    if cache.health_check():
        health_status["services"]["redis"] = {
            "status": "healthy",
            "message": "Connection successful"
        }
    else:
        health_status["services"]["redis"] = {
            "status": "unhealthy",
            "message": "Connection failed"
        }
        health_status["status"] = "unhealthy"

    return health_status


@router.get("/health/detailed")
async def detailed_health_check(db: Session = Depends(get_db)):
    health_status = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "services": {},
        "metrics": {}
    }

    # Database health
    try:
        db.execute(text("SELECT 1"))
        health_status["services"]["database"] = {
            "status": "healthy",
            "message": "Connection successful"
        }

        # Get database metrics
        total_sources = db.query(Source).count()
        active_sources = db.query(Source).filter(Source.is_active == True).count()
        total_articles = db.query(Article).count()

        health_status["metrics"]["database"] = {
            "totalSources": total_sources,
            "activeSources": active_sources,
            "totalArticles": total_articles
        }

    except Exception as e:
        health_status["services"]["database"] = {
            "status": "unhealthy",
            "message": f"Connection failed: {str(e)}"
        }
        health_status["status"] = "unhealthy"

    # Redis health and metrics
    if cache.health_check():
        health_status["services"]["redis"] = {
            "status": "healthy",
            "message": "Connection successful"
        }

        # Try to get some cache metrics
        try:
            info = cache.redis_client.info()
            health_status["metrics"]["redis"] = {
                "connectedClients": info.get("connected_clients", 0),
                "usedMemory": info.get("used_memory_human", "N/A"),
                "totalCommandsProcessed": info.get("total_commands_processed", 0)
            }
        except:
            pass

    else:
        health_status["services"]["redis"] = {
            "status": "unhealthy",
            "message": "Connection failed"
        }
        health_status["status"] = "unhealthy"

    return health_status


@router.get("/health/sources")
async def sources_health_check(db: Session = Depends(get_db)):
    from datetime import timedelta

    sources = db.query(Source).filter(Source.is_active == True).all()
    unhealthy_sources = []
    stale_sources = []

    now = datetime.utcnow()

    for source in sources:
        if source.last_fetched:
            time_since_fetch = now - source.last_fetched.replace(tzinfo=None)
            expected_interval = timedelta(seconds=source.update_frequency * 2)  # Allow 2x the interval

            if time_since_fetch > expected_interval:
                stale_sources.append({
                    "id": source.id,
                    "name": source.name,
                    "lastFetched": source.last_fetched.isoformat(),
                    "timeSinceFetch": str(time_since_fetch),
                    "expectedInterval": str(expected_interval)
                })
        else:
            unhealthy_sources.append({
                "id": source.id,
                "name": source.name,
                "issue": "Never fetched"
            })

    overall_status = "healthy"
    if unhealthy_sources or stale_sources:
        overall_status = "degraded" if not unhealthy_sources else "unhealthy"

    return {
        "status": overall_status,
        "timestamp": datetime.utcnow().isoformat(),
        "totalSources": len(sources),
        "healthySources": len(sources) - len(unhealthy_sources) - len(stale_sources),
        "staleSources": len(stale_sources),
        "unhealthySources": len(unhealthy_sources),
        "details": {
            "stale": stale_sources,
            "unhealthy": unhealthy_sources
        }
    }