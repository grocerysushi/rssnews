#!/usr/bin/env python3
import json
import sys
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.config import settings
from app.models.source import Source
from app.database import Base

def setup_database():
    """Create database tables"""
    engine = create_engine(settings.database_url)
    Base.metadata.create_all(bind=engine)
    return engine

def load_initial_sources():
    """Load initial RSS sources from JSON file"""
    engine = setup_database()
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()

    try:
        # Load sources from JSON
        with open("initial_sources.json", "r") as f:
            data = json.load(f)

        sources_added = 0
        sources_skipped = 0

        for source_data in data["sources"]:
            # Check if source already exists
            existing = db.query(Source).filter(Source.id == source_data["id"]).first()
            if existing:
                print(f"Source {source_data['id']} already exists, skipping...")
                sources_skipped += 1
                continue

            # Create new source
            source = Source(
                id=source_data["id"],
                name=source_data["name"],
                rss_url=source_data["rss_url"],
                category=source_data["category"],
                language=source_data["language"],
                country=source_data.get("country"),
                update_frequency=source_data["update_frequency"],
                is_active=True
            )

            db.add(source)
            sources_added += 1
            print(f"Added source: {source_data['name']} ({source_data['id']})")

        db.commit()
        print(f"\nSetup completed:")
        print(f"- Sources added: {sources_added}")
        print(f"- Sources skipped: {sources_skipped}")
        print(f"- Total sources in database: {db.query(Source).count()}")

    except Exception as e:
        print(f"Error setting up sources: {e}")
        db.rollback()
        sys.exit(1)
    finally:
        db.close()

if __name__ == "__main__":
    load_initial_sources()