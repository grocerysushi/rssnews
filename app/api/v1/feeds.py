from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_, or_
from datetime import datetime, timedelta

from ...api.deps import get_db
from ...models.article import Article
from ...models.source import Source
from ...services.cache import cache, make_feeds_cache_key, make_source_feed_cache_key, make_trending_cache_key

router = APIRouter()


@router.get("/feeds")
async def get_feeds(
    sources: Optional[str] = Query(None, description="Comma-separated source IDs"),
    categories: Optional[str] = Query(None, description="Comma-separated categories"),
    limit: int = Query(20, ge=1, le=100, description="Number of articles to return"),
    page: int = Query(1, ge=1, description="Page number"),
    since: Optional[str] = Query(None, description="ISO date to filter articles since"),
    keywords: Optional[str] = Query(None, description="Search keywords"),
    db: Session = Depends(get_db)
):
    offset = (page - 1) * limit

    # Generate cache key
    cache_key = make_feeds_cache_key(sources, categories, limit, since, keywords)

    # Try to get from cache
    cached_result = cache.get(cache_key)
    if cached_result:
        return cached_result

    # Build query
    query = db.query(Article).join(Source)

    # Apply filters
    if sources:
        source_list = [s.strip() for s in sources.split(',')]
        query = query.filter(Article.source_id.in_(source_list))

    if categories:
        category_list = [c.strip() for c in categories.split(',')]
        query = query.filter(Source.category.in_(category_list))

    if since:
        try:
            since_date = datetime.fromisoformat(since.replace('Z', '+00:00'))
            query = query.filter(Article.published >= since_date)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format for 'since'")

    if keywords:
        search_term = f"%{keywords}%"
        query = query.filter(
            or_(
                Article.title.ilike(search_term),
                Article.description.ilike(search_term)
            )
        )

    # Get total count for pagination
    total = query.count()

    # Apply ordering, limit, and offset
    articles = query.order_by(desc(Article.published)).offset(offset).limit(limit).all()

    # Format response
    result = {
        "status": "success",
        "data": {
            "articles": [
                {
                    "id": article.id,
                    "title": article.title,
                    "description": article.description,
                    "link": article.link,
                    "published": article.published.isoformat(),
                    "updated": article.updated.isoformat() if article.updated else None,
                    "author": article.author,
                    "source": {
                        "id": article.source.id,
                        "name": article.source.name,
                        "category": article.source.category
                    },
                    "tags": article.tags,
                    "mediaUrl": article.media_url
                }
                for article in articles
            ]
        },
        "pagination": {
            "page": page,
            "limit": limit,
            "total": total,
            "hasMore": offset + limit < total
        },
        "meta": {
            "lastUpdated": datetime.utcnow().isoformat(),
            "sourcesCount": db.query(Source).filter(Source.is_active == True).count(),
            "activeFeeds": db.query(Source).filter(Source.is_active == True).count()
        }
    }

    # Cache the result for 5 minutes
    cache.set(cache_key, result, ttl=300)

    return result


@router.get("/feeds/{source_id}")
async def get_source_feed(
    source_id: str,
    limit: int = Query(20, ge=1, le=100, description="Number of articles to return"),
    page: int = Query(1, ge=1, description="Page number"),
    db: Session = Depends(get_db)
):
    # Check if source exists
    source = db.query(Source).filter(Source.id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")

    offset = (page - 1) * limit
    cache_key = make_source_feed_cache_key(source_id, limit)

    # Try cache first
    cached_result = cache.get(cache_key)
    if cached_result:
        return cached_result

    # Get articles for this source
    articles_query = db.query(Article).filter(Article.source_id == source_id)
    total = articles_query.count()

    articles = articles_query.order_by(desc(Article.published)).offset(offset).limit(limit).all()

    result = {
        "status": "success",
        "data": {
            "source": {
                "id": source.id,
                "name": source.name,
                "category": source.category,
                "articlesCount": source.articles_count,
                "lastFetched": source.last_fetched.isoformat() if source.last_fetched else None
            },
            "articles": [
                {
                    "id": article.id,
                    "title": article.title,
                    "description": article.description,
                    "link": article.link,
                    "published": article.published.isoformat(),
                    "updated": article.updated.isoformat() if article.updated else None,
                    "author": article.author,
                    "tags": article.tags,
                    "mediaUrl": article.media_url
                }
                for article in articles
            ]
        },
        "pagination": {
            "page": page,
            "limit": limit,
            "total": total,
            "hasMore": offset + limit < total
        }
    }

    # Cache for 5 minutes
    cache.set(cache_key, result, ttl=300)

    return result


@router.get("/trending")
async def get_trending(
    timeframe: str = Query("24h", description="Timeframe: 1h, 6h, 24h, 7d"),
    limit: int = Query(20, ge=1, le=100, description="Number of trending articles"),
    db: Session = Depends(get_db)
):
    cache_key = make_trending_cache_key(timeframe)

    cached_result = cache.get(cache_key)
    if cached_result:
        return cached_result

    # Calculate time delta
    time_deltas = {
        "1h": timedelta(hours=1),
        "6h": timedelta(hours=6),
        "24h": timedelta(days=1),
        "7d": timedelta(days=7)
    }

    if timeframe not in time_deltas:
        raise HTTPException(status_code=400, detail="Invalid timeframe")

    since_date = datetime.utcnow() - time_deltas[timeframe]

    # For now, trending is based on recency and source popularity
    # In a real implementation, you'd track clicks, shares, etc.
    articles = (
        db.query(Article)
        .join(Source)
        .filter(Article.published >= since_date)
        .filter(Source.is_active == True)
        .order_by(desc(Article.published))
        .limit(limit)
        .all()
    )

    result = {
        "status": "success",
        "data": {
            "timeframe": timeframe,
            "articles": [
                {
                    "id": article.id,
                    "title": article.title,
                    "description": article.description,
                    "link": article.link,
                    "published": article.published.isoformat(),
                    "source": {
                        "id": article.source.id,
                        "name": article.source.name,
                        "category": article.source.category
                    },
                    "tags": article.tags,
                    "mediaUrl": article.media_url
                }
                for article in articles
            ]
        },
        "meta": {
            "generatedAt": datetime.utcnow().isoformat(),
            "articlesCount": len(articles)
        }
    }

    # Cache trending for 15 minutes
    cache.set(cache_key, result, ttl=900)

    return result