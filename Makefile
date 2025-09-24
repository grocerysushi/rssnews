.PHONY: help build up down logs shell test clean setup

help: ## Show this help message
	@echo 'Usage: make [target]'
	@echo ''
	@echo 'Available targets:'
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "\033[36m%-15s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)

build: ## Build Docker containers
	docker-compose build

up: ## Start all services
	docker-compose up -d

down: ## Stop all services
	docker-compose down

logs: ## Show logs from all services
	docker-compose logs -f

logs-api: ## Show API logs
	docker-compose logs -f api

logs-worker: ## Show worker logs
	docker-compose logs -f worker

shell: ## Open shell in API container
	docker-compose exec api bash

shell-db: ## Open psql shell
	docker-compose exec db psql -U rss_user -d rss_news

test: ## Run tests
	docker-compose exec api python -m pytest

setup: ## Initial setup (build, start, load sources)
	docker-compose build
	docker-compose up -d
	sleep 10
	docker-compose exec api python setup_sources.py

clean: ## Clean up containers and volumes
	docker-compose down -v
	docker system prune -f

health: ## Check system health
	curl http://localhost:8000/v1/health

dev-setup: ## Setup for development
	python -m venv venv
	source venv/bin/activate && pip install -r requirements.txt
	echo "Remember to start PostgreSQL and Redis locally"

migrate: ## Run database migrations
	docker-compose exec api alembic upgrade head

seed: ## Load initial RSS sources
	docker-compose exec api python setup_sources.py

backup-db: ## Backup database
	docker-compose exec db pg_dump -U rss_user rss_news > backup_$(shell date +%Y%m%d_%H%M%S).sql

restart-api: ## Restart API service
	docker-compose restart api

restart-worker: ## Restart worker service
	docker-compose restart worker

status: ## Show service status
	docker-compose ps