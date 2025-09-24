# RSS News Aggregation API

A high-performance RSS feed aggregator built with FastAPI, featuring real-time updates, intelligent caching, and comprehensive source management.

## Features

- **RSS-First Approach**: Reliable, publisher-friendly content aggregation
- **Real-time Updates**: Background processing with Celery and Redis
- **Smart Caching**: Multi-layer caching for optimal performance
- **Content Deduplication**: Hash-based duplicate detection
- **Full-text Search**: PostgreSQL-powered search functionality
- **Health Monitoring**: Comprehensive health checks and metrics
- **Docker Ready**: Complete containerization with Docker Compose

## API Endpoints

### Base URL: `http://localhost:8000/v1`

#### Feeds
- `GET /feeds` - Get articles from all sources with filtering
- `GET /feeds/{source-id}` - Get articles from specific RSS source
- `GET /trending` - Get trending articles

#### Sources
- `GET /sources` - List all RSS sources
- `GET /sources/{id}` - Get specific source details
- `POST /sources` - Add new RSS source (admin)
- `DELETE /sources/{id}` - Remove RSS source (admin)

#### Categories & Search
- `GET /categories` - List available news categories
- `GET /search?q=query` - Search articles
- `GET /search/suggestions?q=partial` - Get search suggestions

#### Health & Monitoring
- `GET /health` - Basic health check
- `GET /health/detailed` - Detailed system metrics
- `GET /health/sources` - RSS sources health status

## Quick Start

### Using Docker Compose (Recommended)

1. **Clone and configure**:
   ```bash
   git clone <repository>
   cd rssaggregation
   cp .env.example .env
   # Edit .env with your settings
   ```

2. **Start all services**:
   ```bash
   docker-compose up -d
   ```

3. **Initialize database and sources**:
   ```bash
   docker-compose exec api python setup_sources.py
   ```

4. **Access the API**:
   - API: http://localhost:8000
   - Documentation: http://localhost:8000/docs
   - Health Check: http://localhost:8000/v1/health

### Manual Setup

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Setup PostgreSQL and Redis**:
   ```bash
   # PostgreSQL
   createdb rss_news

   # Redis
   redis-server
   ```

3. **Run database migrations**:
   ```bash
   alembic upgrade head
   ```

4. **Load initial RSS sources**:
   ```bash
   python setup_sources.py
   ```

5. **Start services**:
   ```bash
   # API Server
   uvicorn app.main:app --host 0.0.0.0 --port 8000

   # Background Worker
   celery -A app.tasks.celery_app worker -l info

   # Task Scheduler
   celery -A app.tasks.celery_app beat -l info
   ```

## Configuration

Key environment variables in `.env`:

```env
DATABASE_URL=postgresql://user:password@localhost:5432/rss_news
REDIS_URL=redis://localhost:6379/0
CELERY_BROKER_URL=redis://localhost:6379/1
SECRET_KEY=your-secret-key-here
FEED_UPDATE_INTERVAL=900  # 15 minutes
```

## RSS Sources

The system comes pre-configured with 25+ high-quality RSS sources:

### Categories
- **World News**: BBC, Reuters, AP News, NPR, Guardian, CNN, NYT
- **Technology**: TechCrunch, Ars Technica, Wired, The Verge, Engadget, Hacker News
- **Business**: Wall Street Journal, Financial Times, Bloomberg, Reuters Business
- **Science**: Science Daily, New Scientist, Nature News
- **Politics**: Politico

### Source Management
- Add new sources via `/v1/sources` endpoint
- Automatic health monitoring and failure detection
- Configurable update frequencies per source
- Content deduplication across sources

## Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Nginx Proxy   │────│   FastAPI App    │────│   PostgreSQL    │
│  (Rate Limiting)│    │  (API Endpoints) │    │   (Articles)    │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                                │
                       ┌────────┴────────┐
                       │      Redis      │
                       │ (Cache + Queue) │
                       └─────────────────┘
                                │
                       ┌────────┴────────┐
                       │ Celery Workers  │
                       │ (RSS Processing)│
                       └─────────────────┘
```

## Performance

- **Caching**: Redis-based multi-layer caching (5-30min TTL)
- **Background Processing**: Async RSS parsing and content processing
- **Rate Limiting**: Nginx-based API rate limiting
- **Database Optimization**: Indexed queries and connection pooling
- **Content Deduplication**: Prevents duplicate articles across sources

## Monitoring

### Health Checks
- Database connectivity
- Redis connectivity
- RSS source health
- Feed update status

### Metrics
- Total articles and sources
- Cache hit rates
- Processing times
- Error rates per source

## Development

### Adding New RSS Sources

```python
# Via API
POST /v1/sources
{
    "id": "example-news",
    "name": "Example News",
    "rss_url": "https://example.com/rss.xml",
    "category": "technology",
    "language": "en",
    "update_frequency": 900
}
```

### Testing RSS Parsing

```bash
# Test individual source processing
docker-compose exec api python -c "
from app.services.feed_processor import FeedProcessor
from app.database import SessionLocal
db = SessionLocal()
processor = FeedProcessor(db)
result = await processor.process_source('bbc-world')
print(result)
"
```

### Database Migrations

```bash
# Create new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head
```

## Security

- Input validation and sanitization
- Rate limiting (10 req/s per IP)
- CORS configuration
- No exposed secrets in logs
- Non-root container execution

## License

MIT License - see LICENSE file for details.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Submit a pull request

## Support

- GitHub Issues: Report bugs and feature requests
- API Documentation: Available at `/docs` endpoint
- Health Monitoring: Use `/v1/health` endpoints