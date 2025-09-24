# 🚂 Railway Deployment Guide

## Quick Deployment

### Option 1: Automated Script
```bash
# Run the deployment script
bash deploy.sh
```

### Option 2: Manual Steps
```bash
# 1. Login to Railway
railway login

# 2. Create new project
railway new rss-news-api

# 3. Deploy
railway up
```

## Required Services

Your RSS API needs these Railway services:

### 1. PostgreSQL Database
- Add PostgreSQL plugin in Railway dashboard
- Railway will provide `DATABASE_URL` automatically

### 2. Redis Cache
- Add Redis plugin in Railway dashboard
- Railway will provide `REDIS_URL` automatically

### 3. Environment Variables
Set these in Railway dashboard:

```env
SECRET_KEY=your-super-secret-production-key-here
DEBUG=False
FEED_UPDATE_INTERVAL=900
MAX_ARTICLES_PER_FEED=1000
```

## Post-Deployment Setup

### 1. Initialize Database
```bash
# Connect to your Railway project
railway shell

# Run database initialization
python setup_sources.py
```

### 2. Verify Deployment
Your API will be available at: `https://your-project.railway.app`

Test endpoints:
- `GET /` - API info
- `GET /v1/health` - Health check
- `GET /v1/feeds` - Latest articles
- `GET /docs` - API documentation

## Architecture on Railway

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   FastAPI App   │────│   PostgreSQL     │    │      Redis      │
│  (Main Service) │    │   (Database)     │    │    (Cache)      │
└─────────────────┘    └──────────────────┘    └─────────────────┘
         │
    ┌────┴────┐
    │ Workers │ (Background RSS processing)
    └─────────┘
```

## Scaling

Railway automatically scales your application. For high traffic:

1. **Enable autoscaling** in Railway dashboard
2. **Increase worker instances** for RSS processing
3. **Monitor** using Railway metrics

## Monitoring

- **Health checks**: `/v1/health`
- **RSS status**: `/v1/health/sources`
- **Railway metrics**: Built-in dashboard
- **Logs**: `railway logs`

## Troubleshooting

### Common Issues:

1. **Database connection failed**
   - Verify `DATABASE_URL` is set
   - Check PostgreSQL service status

2. **Redis connection failed**
   - Verify `REDIS_URL` is set
   - Check Redis service status

3. **RSS feeds not updating**
   - Check worker service logs
   - Verify Celery configuration

### Debug Commands:
```bash
# View logs
railway logs

# Connect to shell
railway shell

# Check environment variables
railway variables

# Check service status
railway status
```

## Production Checklist

- ✅ PostgreSQL service added
- ✅ Redis service added
- ✅ Environment variables configured
- ✅ Domain/URL configured
- ✅ Database initialized with sources
- ✅ Health checks passing
- ✅ Worker services running
- ✅ RSS feeds processing

Your RSS News Aggregation API is now production-ready on Railway! 🚀