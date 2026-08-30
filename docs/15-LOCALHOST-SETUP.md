# 15 - Localhost Setup Guide

## Document Info
- **Version**: 1.0
- **Date**: 2026-08-29
- **Status**: APPROVED

---

## 1. Prerequisites

### 1.1 Software Requirements
- Docker Desktop 4.0+
- Docker Compose 2.0+
- 8GB RAM minimum
- 20GB free disk space

### 1.2 Optional (for local development)
- Python 3.11+
- Node.js 20+
- PostgreSQL 16 client tools

---

## 2. Quick Start

### 2.1 Clone and Configure

```bash
# Clone repository
git clone <repository-url>
cd football-intelligence

# Copy environment file
cp .env.example .env
```

### 2.2 Start Services

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f
```

### 2.3 Initialize Database

```bash
# Run migrations
docker-compose exec api alembic upgrade head

# Seed initial data
docker-compose exec api python scripts/quick_start.py
```

### 2.4 Access Services

| Service | URL |
|---------|-----|
| Frontend | http://localhost:3000 |
| API | http://localhost:8000 |
| API Docs | http://localhost:8000/docs |
| Database | localhost:5432 |
| Redis | localhost:6379 |

---

## 3. Development Workflow

### 3.1 Backend Development

```bash
# Enter API container
docker-compose exec api bash

# Run tests
pytest tests/ -v

# Run specific test
pytest tests/unit/test_probabilities.py -v

# View logs
docker-compose logs -f api
```

### 3.2 Frontend Development

```bash
# Enter frontend container
docker-compose exec web bash

# Run dev server with hot reload
npm run dev
```

### 3.3 Database Access

```bash
# Connect to PostgreSQL
docker-compose exec postgres psql -U postgres -d football_intelligence

# Run SQL
docker-compose exec postgres psql -U postgres -d football_intelligence -c "SELECT * FROM teams LIMIT 5;"
```

---

## 4. Troubleshooting

### 4.1 Port Conflicts

If ports 3000, 8000, 5432, or 6379 are in use:

```bash
# Edit docker-compose.yml and change ports
ports:
  - "3001:3000"  # Frontend on 3001
```

### 4.2 Database Connection Issues

```bash
# Check PostgreSQL logs
docker-compose logs postgres

# Reset database
docker-compose down -v
docker-compose up -d
docker-compose exec api alembic upgrade head
```

### 4.3 Clean Restart

```bash
# Stop all services and remove volumes
docker-compose down -v

# Remove containers, images, volumes
docker-compose down --volumes --rmi all

# Fresh start
docker-compose up -d
```

---

## 5. Environment Variables Reference

| Variable | Default | Description |
|----------|---------|-------------|
| DATABASE_URL | postgresql+asyncpg://... | PostgreSQL connection |
| REDIS_URL | redis://localhost:6379/0 | Redis connection |
| DEBUG | true | Enable debug mode |
| LOG_LEVEL | INFO | Logging level |
| FOOTBALL_DATA_API_KEY | - | Football-data.org API key |
| OPENCODE_API_KEY | - | OpenRouter API key |

---

## 6. Document History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-08-29 | System | Initial setup guide |
