#!/usr/bin/env python3
import asyncio
import sys
import os
sys.path.append('.')

from app.database import SessionLocal
from app.services.feed_processor import FeedProcessor


async def test_feed_processing():
    """Test RSS feed processing directly"""
    db = SessionLocal()
    processor = FeedProcessor(db)

    try:
        print("Testing BBC World RSS feed processing...")
        result = await processor.process_source("bbc-world")
        print(f"Result: {result}")

        print("\nTesting TechCrunch RSS feed processing...")
        result2 = await processor.process_source("techcrunch")
        print(f"Result: {result2}")

        print("\nTesting Hacker News RSS feed processing...")
        result3 = await processor.process_source("hackernews")
        print(f"Result: {result3}")

        await processor.close()
        db.close()

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

        await processor.close()
        db.close()


if __name__ == "__main__":
    asyncio.run(test_feed_processing())