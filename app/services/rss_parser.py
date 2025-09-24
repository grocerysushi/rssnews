import feedparser
import hashlib
import json
import uuid
from datetime import datetime
from typing import List, Dict, Optional
from dateutil.parser import parse as parse_date
import httpx
from bs4 import BeautifulSoup


class RSSParser:
    def __init__(self):
        self.session = httpx.AsyncClient(
            timeout=30.0,
            headers={
                'User-Agent': 'RSS-Aggregator/1.0 (https://api.rssaggregator.com)'
            }
        )

    async def fetch_feed(self, url: str, last_modified: Optional[str] = None,
                        etag: Optional[str] = None) -> Dict:
        headers = {}
        if last_modified:
            headers['If-Modified-Since'] = last_modified
        if etag:
            headers['If-None-Match'] = etag

        try:
            response = await self.session.get(url, headers=headers)

            if response.status_code == 304:
                return {"status": "not_modified", "entries": []}

            if response.status_code != 200:
                return {"status": "error", "error": f"HTTP {response.status_code}"}

            feed_data = feedparser.parse(response.content)

            if feed_data.bozo and feed_data.bozo_exception:
                return {"status": "parse_error", "error": str(feed_data.bozo_exception)}

            return {
                "status": "success",
                "feed": feed_data,
                "last_modified": response.headers.get("Last-Modified"),
                "etag": response.headers.get("ETag")
            }

        except Exception as e:
            return {"status": "error", "error": str(e)}

    def parse_entry(self, entry, source_id: str) -> Dict:
        try:
            # Extract basic fields
            title = self._clean_text(entry.get('title', ''))
            description = self._clean_text(entry.get('description', ''))
            link = entry.get('link', '')
            author = entry.get('author', '')

            # Parse dates
            published = self._parse_date(entry.get('published_parsed') or entry.get('updated_parsed'))
            updated = self._parse_date(entry.get('updated_parsed'))

            # Get GUID or fallback to link
            guid = entry.get('id') or entry.get('guid') or link

            # Extract tags
            tags = self._extract_tags(entry)

            # Extract media URL
            media_url = self._extract_media_url(entry)

            # Generate content hash for deduplication
            content_hash = self._generate_content_hash(title, link, published)

            # Generate UUID for primary key
            article_id = str(uuid.uuid4())

            return {
                "id": article_id,
                "title": title,
                "description": description,
                "link": link,
                "author": author,
                "published": published,
                "updated": updated,
                "guid": guid,
                "content_hash": content_hash,
                "media_url": media_url,
                "tags": json.dumps(tags) if tags else None,
                "source_id": source_id
            }

        except Exception as e:
            raise ValueError(f"Error parsing entry: {str(e)}")

    def _clean_text(self, text: str) -> str:
        if not text:
            return ""

        # Remove HTML tags
        soup = BeautifulSoup(text, 'html.parser')
        return soup.get_text().strip()

    def _parse_date(self, date_tuple) -> Optional[datetime]:
        if not date_tuple:
            return None

        try:
            # feedparser returns time.struct_time
            if hasattr(date_tuple, 'tm_year'):
                return datetime(*date_tuple[:6])
            return None
        except (ValueError, TypeError):
            return None

    def _extract_tags(self, entry) -> List[str]:
        tags = []

        # From tags field
        if hasattr(entry, 'tags'):
            for tag in entry.tags:
                if hasattr(tag, 'term'):
                    tags.append(tag.term)

        # From categories
        if hasattr(entry, 'category'):
            tags.append(entry.category)

        return list(set(tags))  # Remove duplicates

    def _extract_media_url(self, entry) -> Optional[str]:
        # Try enclosures first
        if hasattr(entry, 'enclosures'):
            for enclosure in entry.enclosures:
                if hasattr(enclosure, 'type') and enclosure.type.startswith('image/'):
                    return enclosure.href

        # Try media content
        if hasattr(entry, 'media_content'):
            for media in entry.media_content:
                if hasattr(media, 'type') and media.type.startswith('image/'):
                    return media.get('url')

        # Try media thumbnail
        if hasattr(entry, 'media_thumbnail'):
            if entry.media_thumbnail:
                return entry.media_thumbnail[0].get('url')

        return None

    def _generate_content_hash(self, title: str, link: str, published: Optional[datetime]) -> str:
        content = f"{title}|{link}|{published}"
        return hashlib.sha256(content.encode('utf-8')).hexdigest()

    async def close(self):
        await self.session.aclose()