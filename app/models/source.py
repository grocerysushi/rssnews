from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from ..database import Base


class Source(Base):
    __tablename__ = "sources"

    id = Column(String, primary_key=True)
    name = Column(String(255), nullable=False)
    rss_url = Column(Text, nullable=False, unique=True)
    category = Column(String(100), nullable=False)
    language = Column(String(10), default="en")
    country = Column(String(10))
    update_frequency = Column(Integer, default=900)  # seconds
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_fetched = Column(DateTime(timezone=True))
    last_modified = Column(String(255))  # HTTP Last-Modified header
    etag = Column(String(255))  # HTTP ETag header
    articles_count = Column(Integer, default=0)

    # Use string reference to avoid circular import
    articles = relationship("Article", back_populates="source", cascade="all, delete-orphan")