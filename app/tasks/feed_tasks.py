from celery import shared_task
from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine
import logging

from ..config import settings
from ..services.feed_processor import FeedProcessor
from ..models.source import Source
from ..services.cache import cache

logger = logging.getLogger(__name__)

# Create engine and session for background tasks
engine = create_engine(settings.database_url)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@shared_task(bind=True, name="app.tasks.feed_tasks.process_feed")
def process_feed(self, source_id: str):
    import asyncio

    async def _process():
        db = SessionLocal()
        processor = FeedProcessor(db)

        logger.info(f"Processing feed for source: {source_id}")
        result = await processor.process_source(source_id)

        await processor.close()
        db.close()
        return result

    try:
        result = asyncio.run(_process())

        # Invalidate related caches on successful update
        if result.get("status") == "success" and result.get("new_articles", 0) > 0:
            cache.invalidate_pattern("feeds*")
            cache.invalidate_pattern(f"source_feed:{source_id}*")
            cache.invalidate_pattern("trending*")

        logger.info(f"Completed processing source {source_id}: {result}")
        return result

    except Exception as e:
        logger.error(f"Error processing feed {source_id}: {str(e)}")
        return {
            "status": "error",
            "source_id": source_id,
            "error": str(e)
        }


@shared_task(bind=True, name="app.tasks.feed_tasks.process_all_feeds")
def process_all_feeds(self):
    import asyncio

    async def _process():
        db = SessionLocal()
        processor = FeedProcessor(db)

        logger.info("Starting batch processing of all active feeds")
        result = await processor.process_all_active_sources()

        await processor.close()
        db.close()
        return result

    try:
        result = asyncio.run(_process())

        # Invalidate caches if there were updates
        if result.get("total_new_articles", 0) > 0:
            cache.invalidate_pattern("feeds*")
            cache.invalidate_pattern("source_feed*")
            cache.invalidate_pattern("trending*")
            cache.invalidate_pattern("categories*")

        logger.info(f"Batch processing completed: {result}")
        return result

    except Exception as e:
        logger.error(f"Error in batch feed processing: {str(e)}")
        return {
            "status": "error",
            "error": str(e)
        }


@shared_task(bind=True, name="app.tasks.feed_tasks.cleanup_old_articles")
def cleanup_old_articles(self, days_to_keep: int = 30):
    import asyncio

    async def _cleanup():
        db = SessionLocal()
        processor = FeedProcessor(db)

        logger.info(f"Starting cleanup of articles older than {days_to_keep} days")
        deleted_count = processor.cleanup_old_articles(days_to_keep)

        await processor.close()
        db.close()
        return deleted_count

    try:
        deleted_count = asyncio.run(_cleanup())

        # Invalidate caches after cleanup
        cache.invalidate_pattern("feeds*")
        cache.invalidate_pattern("source_feed*")
        cache.invalidate_pattern("sources*")

        logger.info(f"Cleanup completed: {deleted_count} articles removed")
        return {
            "status": "success",
            "deleted_articles": deleted_count
        }

    except Exception as e:
        logger.error(f"Error in cleanup task: {str(e)}")
        return {
            "status": "error",
            "error": str(e)
        }


@shared_task(bind=True, name="app.tasks.feed_tasks.process_high_priority_feeds")
def process_high_priority_feeds(self):
    try:
        db = SessionLocal()

        # Get high-priority sources (news, breaking news) - shorter update intervals
        high_priority_sources = db.query(Source).filter(
            Source.is_active == True,
            Source.update_frequency <= 600,  # 10 minutes or less
            Source.category.in_(["world", "breaking", "politics"])
        ).all()

        results = []
        processor = FeedProcessor(db)

        for source in high_priority_sources:
            result = processor.process_source(source.id)
            results.append(result)

        processor.close()
        db.close()

        # Invalidate caches if there were updates
        new_articles = sum(r.get("new_articles", 0) for r in results if r.get("status") == "success")
        if new_articles > 0:
            cache.invalidate_pattern("feeds*")
            cache.invalidate_pattern("trending*")

        logger.info(f"High-priority processing completed: {len(high_priority_sources)} sources, {new_articles} new articles")
        return {
            "status": "success",
            "sources_processed": len(high_priority_sources),
            "total_new_articles": new_articles,
            "results": results
        }

    except Exception as e:
        logger.error(f"Error in high-priority feed processing: {str(e)}")
        return {
            "status": "error",
            "error": str(e)
        }