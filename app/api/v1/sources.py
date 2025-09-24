from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, HttpUrl

from ...api.deps import get_db
from ...models.source import Source
from ...models.article import Article
from ...services.cache import cache, make_sources_cache_key, make_categories_cache_key

router = APIRouter()


class SourceCreate(BaseModel):
    id: str
    name: str
    rss_url: HttpUrl
    category: str
    language: str = "en"
    country: str = None
    update_frequency: int = 900


class SourceResponse(BaseModel):
    id: str
    name: str
    category: str
    language: str
    country: str = None
    articlesCount: int
    lastFetched: str = None
    updateFrequency: str
    status: str

    class Config:
        from_attributes = True


@router.get("/sources")
async def get_sources(db: Session = Depends(get_db)):
    cache_key = make_sources_cache_key()

    cached_result = cache.get(cache_key)
    if cached_result:
        return cached_result

    sources = db.query(Source).all()

    def format_frequency(seconds: int) -> str:
        if seconds < 60:
            return f"{seconds}s"
        elif seconds < 3600:
            return f"{seconds // 60}min"
        else:
            return f"{seconds // 3600}h"

    result = {
        "status": "success",
        "data": {
            "sources": [
                {
                    "id": source.id,
                    "name": source.name,
                    "category": source.category,
                    "language": source.language,
                    "country": source.country,
                    "articlesCount": source.articles_count,
                    "lastFetched": source.last_fetched.isoformat() if source.last_fetched else None,
                    "updateFrequency": format_frequency(source.update_frequency),
                    "status": "active" if source.is_active else "inactive"
                }
                for source in sources
            ]
        }
    }

    # Cache for 10 minutes
    cache.set(cache_key, result, ttl=600)
    return result


@router.get("/sources/{source_id}")
async def get_source(source_id: str, db: Session = Depends(get_db)):
    source = db.query(Source).filter(Source.id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")

    return {
        "status": "success",
        "data": {
            "source": {
                "id": source.id,
                "name": source.name,
                "rssUrl": str(source.rss_url),
                "category": source.category,
                "language": source.language,
                "country": source.country,
                "updateFrequency": source.update_frequency,
                "isActive": source.is_active,
                "articlesCount": source.articles_count,
                "lastFetched": source.last_fetched.isoformat() if source.last_fetched else None,
                "createdAt": source.created_at.isoformat() if source.created_at else None
            }
        }
    }


@router.post("/sources", status_code=201)
async def create_source(source: SourceCreate, db: Session = Depends(get_db)):
    # Check if source already exists
    existing = db.query(Source).filter(Source.id == source.id).first()
    if existing:
        raise HTTPException(status_code=400, detail="Source with this ID already exists")

    # Check if RSS URL already exists
    existing_url = db.query(Source).filter(Source.rss_url == str(source.rss_url)).first()
    if existing_url:
        raise HTTPException(status_code=400, detail="Source with this RSS URL already exists")

    # Create new source
    db_source = Source(
        id=source.id,
        name=source.name,
        rss_url=str(source.rss_url),
        category=source.category,
        language=source.language,
        country=source.country,
        update_frequency=source.update_frequency,
        is_active=True
    )

    db.add(db_source)
    db.commit()
    db.refresh(db_source)

    # Invalidate sources cache
    cache.invalidate_pattern("sources*")

    return {
        "status": "success",
        "data": {
            "source": {
                "id": db_source.id,
                "name": db_source.name,
                "rssUrl": db_source.rss_url,
                "category": db_source.category,
                "language": db_source.language,
                "country": db_source.country,
                "updateFrequency": db_source.update_frequency,
                "isActive": db_source.is_active
            }
        },
        "message": "Source created successfully"
    }


@router.delete("/sources/{source_id}")
async def delete_source(source_id: str, db: Session = Depends(get_db)):
    source = db.query(Source).filter(Source.id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")

    # Delete associated articles first (cascade should handle this, but being explicit)
    db.query(Article).filter(Article.source_id == source_id).delete()

    # Delete source
    db.delete(source)
    db.commit()

    # Invalidate caches
    cache.invalidate_pattern("sources*")
    cache.invalidate_pattern("feeds*")
    cache.invalidate_pattern("categories*")

    return {
        "status": "success",
        "message": f"Source {source_id} deleted successfully"
    }


@router.get("/categories")
async def get_categories(db: Session = Depends(get_db)):
    cache_key = make_categories_cache_key()

    cached_result = cache.get(cache_key)
    if cached_result:
        return cached_result

    # Get unique categories from active sources
    categories = (
        db.query(Source.category)
        .filter(Source.is_active == True)
        .distinct()
        .all()
    )

    # Get article counts per category
    category_data = []
    for (category,) in categories:
        article_count = (
            db.query(Article)
            .join(Source)
            .filter(Source.category == category, Source.is_active == True)
            .count()
        )

        source_count = (
            db.query(Source)
            .filter(Source.category == category, Source.is_active == True)
            .count()
        )

        category_data.append({
            "name": category,
            "articleCount": article_count,
            "sourceCount": source_count
        })

    # Sort by article count descending
    category_data.sort(key=lambda x: x["articleCount"], reverse=True)

    result = {
        "status": "success",
        "data": {
            "categories": category_data
        }
    }

    # Cache for 30 minutes
    cache.set(cache_key, result, ttl=1800)
    return result