from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, Index
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from ..database import Base


class Article(Base):
    __tablename__ = "articles"

    id = Column(String, primary_key=True)  # UUID
    title = Column(Text, nullable=False)
    description = Column(Text)
    link = Column(Text, nullable=False)
    author = Column(String(255))
    published = Column(DateTime(timezone=True), nullable=False)
    updated = Column(DateTime(timezone=True))
    guid = Column(String(500), nullable=False)
    content_hash = Column(String(64))  # For deduplication
    media_url = Column(Text)
    language = Column(String(10))
    tags = Column(Text)  # JSON string of tags array
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    source_id = Column(String, ForeignKey("sources.id"), nullable=False)
    source = relationship("Source", back_populates="articles")

    # Indexes for performance
    __table_args__ = (
        Index('idx_published', 'published'),
        Index('idx_source_id', 'source_id'),
        Index('idx_guid', 'guid'),
        Index('idx_content_hash', 'content_hash'),
        Index('idx_source_published', 'source_id', 'published'),
    )