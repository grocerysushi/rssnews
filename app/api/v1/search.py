from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc, or_, and_, text

from ...api.deps import get_db
from ...models.article import Article
from ...models.source import Source

router = APIRouter()


@router.get("/search")
async def search_articles(
    q: str = Query(..., min_length=2, description="Search query"),
    sources: Optional[str] = Query(None, description="Comma-separated source IDs"),
    categories: Optional[str] = Query(None, description="Comma-separated categories"),
    limit: int = Query(20, ge=1, le=100, description="Number of results to return"),
    page: int = Query(1, ge=1, description="Page number"),
    db: Session = Depends(get_db)
):
    offset = (page - 1) * limit

    # Build base query
    query = db.query(Article).join(Source)

    # Apply filters
    if sources:
        source_list = [s.strip() for s in sources.split(',')]
        query = query.filter(Article.source_id.in_(source_list))

    if categories:
        category_list = [c.strip() for c in categories.split(',')]
        query = query.filter(Source.category.in_(category_list))

    # Full-text search using PostgreSQL features
    search_terms = q.strip().split()
    search_conditions = []

    for term in search_terms:
        search_term = f"%{term}%"
        search_conditions.append(
            or_(
                Article.title.ilike(search_term),
                Article.description.ilike(search_term),
                Article.author.ilike(search_term)
            )
        )

    if search_conditions:
        query = query.filter(and_(*search_conditions))

    # Get total count
    total = query.count()

    # Apply ordering and pagination
    articles = (
        query.order_by(desc(Article.published))
        .offset(offset)
        .limit(limit)
        .all()
    )

    return {
        "status": "success",
        "data": {
            "query": q,
            "articles": [
                {
                    "id": article.id,
                    "title": article.title,
                    "description": article.description,
                    "link": article.link,
                    "published": article.published.isoformat(),
                    "author": article.author,
                    "source": {
                        "id": article.source.id,
                        "name": article.source.name,
                        "category": article.source.category
                    },
                    "tags": article.tags,
                    "mediaUrl": article.media_url,
                    "relevanceScore": 1.0  # Placeholder for future ranking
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
            "searchTerms": search_terms,
            "resultsFound": len(articles),
            "totalMatches": total
        }
    }


@router.get("/search/suggestions")
async def get_search_suggestions(
    q: str = Query(..., min_length=1, description="Partial search query"),
    limit: int = Query(10, ge=1, le=20, description="Number of suggestions"),
    db: Session = Depends(get_db)
):
    # Get popular search terms from article titles
    search_term = f"%{q}%"

    # Find articles with matching titles to suggest popular terms
    suggestions = (
        db.query(Article.title)
        .filter(Article.title.ilike(search_term))
        .order_by(desc(Article.published))
        .limit(limit * 2)  # Get more to filter
        .all()
    )

    # Extract meaningful terms from titles
    suggestion_terms = set()
    for (title,) in suggestions:
        words = title.lower().split()
        for word in words:
            if (len(word) > 3 and
                q.lower() in word.lower() and
                word.isalpha()):
                suggestion_terms.add(word.capitalize())

    # Limit to requested number
    suggestion_list = sorted(list(suggestion_terms))[:limit]

    return {
        "status": "success",
        "data": {
            "query": q,
            "suggestions": suggestion_list
        }
    }