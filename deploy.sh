#!/bin/bash

echo "🚂 Railway Deployment Script for RSS News Aggregation API"
echo "========================================================="

# Check if railway CLI is installed
if ! command -v railway &> /dev/null; then
    echo "❌ Railway CLI not found. Installing..."
    npm install -g @railway/cli
fi

echo "✅ Railway CLI is ready"

# Login to Railway (interactive)
echo "🔐 Logging in to Railway..."
railway login

# Create new project
echo "🆕 Creating new Railway project..."
railway new rss-news-api

# Deploy the application
echo "🚀 Deploying RSS News Aggregation API..."
railway up

# Show project info
echo "📊 Project Information:"
railway status

echo ""
echo "🎉 Deployment complete!"
echo ""
echo "📋 Next steps:"
echo "1. Go to Railway dashboard to set environment variables"
echo "2. Add PostgreSQL and Redis services"
echo "3. Configure the domain/URL"
echo ""
echo "Required environment variables:"
echo "- SECRET_KEY=your-production-secret-key"
echo "- DEBUG=False"
echo "- FEED_UPDATE_INTERVAL=900"
echo "- MAX_ARTICLES_PER_FEED=1000"