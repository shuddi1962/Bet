# Setup Guide

## Prerequisites

- Docker and Docker Compose
- Node.js 20+ (for frontend development)
- Python 3.11+ (for backend development)

## Quick Start with Docker

1. Clone the repository
2. Copy environment file:
   ```bash
   cp .env.example .env
   ```
3. Start the stack:
   ```bash
   docker-compose up -d
   ```
4. Run database migrations:
   ```bash
   docker-compose exec api alembic upgrade head
   ```
5. Seed initial data:
   ```bash
   docker-compose exec api python -m app.scripts.seed_db
   ```

Access:
- Frontend: http://localhost:3000
- API: http://localhost:8000
- API Docs: http://localhost:8000/docs

## Local Development

### Backend

```bash
cd apps/api
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Set environment:
```bash
export DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/football_intelligence
export REDIS_URL=redis://localhost:6379/0
```

Run migrations:
```bash
alembic upgrade head
```

Start server:
```bash
uvicorn app.main:app --reload
```

### Frontend

```bash
cd apps/web
npm install
npm run dev
```

## Importing Historical Data

1. Start the stack
2. Run the collector:
   ```bash
   python scripts/collect_historical.py --league PL --seasons 2020-2024
   ```
3. Import to database:
   ```bash
   python scripts/import_historical_data.py
   ```

## Running Tests

```bash
cd apps/api
pytest tests/ -v
```

## Database

- PostgreSQL 16
- Connection: `postgresql://postgres:postgres@localhost:5432/football_intelligence`
- Migrations: `apps/api/alembic/`

## Redis

- Connection: `redis://localhost:6379/0`

## Troubleshooting

### Port conflicts
If ports 3000, 8000, 5432, or 6379 are in use, modify `docker-compose.yml`.

### Database connection issues
Ensure PostgreSQL is running and credentials match `.env`.

### Migration errors
Reset the database:
```bash
docker-compose down -v
docker-compose up -d
docker-compose exec api alembic upgrade head
```
