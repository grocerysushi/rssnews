from typing import List, Dict, Optional
from sqlalchemy.orm import Session
from datetime import datetime, timezone
import logging

from ..models.source import Source
from ..models.article import Article
from ..database import get_db
from .rss_parser import RSSParser

logger = logging.getLogger(__name__)


class FeedProcessor:
    def __init__(self, db: Session):
        self.db = db
        self.parser = RSSParser()

    async def process_source(self, source_id: str) -> Dict[str, any]:
        try:
            source = self.db.query(Source).filter(Source.id == source_id).first()
            if not source:
                return {"status": "error", "error": "Source not found"}

            if not source.is_active:
                return {"status": "skipped", "reason": "Source inactive"}

            # Fetch feed with conditional requests
            feed_result = await self.parser.fetch_feed(
                source.rss_url,
                source.last_modified,
                source.etag
            )

            if feed_result["status"] == "not_modified":
                self._update_source_metadata(source)
                return {
                    "status": "no_update",
                    "source_id": source_id,
                    "articles_processed": 0
                }

            if feed_result["status"] != "success":
                logger.error(f"Error fetching feed {source_id}: {feed_result.get('error')}")
                return {
                    "status": "error",
                    "source_id": source_id,
                    "error": feed_result.get('error')
                }

            feed = feed_result["feed"]
            new_articles = 0
            updated_articles = 0

            # Process each entry
            for entry in feed.entries:
                try:
                    article_data = self.parser.parse_entry(entry, source_id)
                    result = await self._process_article(article_data)

                    if result == "new":
                        new_articles += 1
                    elif result == "updated":
                        updated_articles += 1

                except Exception as e:
                    logger.error(f"Error processing entry from {source_id}: {str(e)}")
                    continue

            # Update source metadata
            source.last_fetched = datetime.now(timezone.utc)
            source.last_modified = feed_result.get("last_modified")
            source.etag = feed_result.get("etag")

            # Update article count
            source.articles_count = self.db.query(Article).filter(
                Article.source_id == source_id
            ).count()

            self.db.commit()

            return {
                "status": "success",
                "source_id": source_id,
                "articles_processed": new_articles + updated_articles,
                "new_articles": new_articles,
                "updated_articles": updated_articles
            }

        except Exception as e:
            self.db.rollback()
            logger.error(f"Error processing source {source_id}: {str(e)}")
            return {
                "status": "error",
                "source_id": source_id,
                "error": str(e)
            }

    async def _process_article(self, article_data: Dict) -> str:
        # Check if article already exists by GUID
        existing_article = self.db.query(Article).filter(
            Article.guid == article_data["guid"],
            Article.source_id == article_data["source_id"]
        ).first()

        if existing_article:
            # Check if content has changed using hash
            if existing_article.content_hash != article_data["content_hash"]:
                # Update existing article
                for key, value in article_data.items():
                    if key != "id":  # Don't update the primary key
                        setattr(existing_article, key, value)
                return "updated"
            else:
                return "unchanged"
        else:
            # Check for potential duplicates using content hash
            duplicate = self.db.query(Article).filter(
                Article.content_hash == article_data["content_hash"]
            ).first()

            if duplicate:
                logger.info(f"Potential duplicate found for article: {article_data['title']}")
                return "duplicate"

            # Create new article
            article = Article(**article_data)
            self.db.add(article)
            return "new"

    def _update_source_metadata(self, source: Source):
        source.last_fetched = datetime.now(timezone.utc)
        self.db.commit()

    async def process_all_active_sources(self) -> Dict[str, any]:
        active_sources = self.db.query(Source).filter(Source.is_active == True).all()

        results = {
            "total_sources": len(active_sources),
            "processed": 0,
            "errors": 0,
            "total_new_articles": 0,
            "source_results": []
        }

        for source in active_sources:
            result = await self.process_source(source.id)
            results["source_results"].append(result)

            if result["status"] == "success":
                results["processed"] += 1
                results["total_new_articles"] += result.get("new_articles", 0)
            else:
                results["errors"] += 1

        return results

    def cleanup_old_articles(self, days_to_keep: int = 30):
        from datetime import timedelta
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=days_to_keep)

        deleted_count = self.db.query(Article).filter(
            Article.published < cutoff_date
        ).delete()

        # Update article counts for all sources
        sources = self.db.query(Source).all()
        for source in sources:
            source.articles_count = self.db.query(Article).filter(
                Article.source_id == source.id
            ).count()

        self.db.commit()

        logger.info(f"Cleaned up {deleted_count} old articles")
        return deleted_count

    async def close(self):
        await self.parser.close()