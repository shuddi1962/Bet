# Football Intelligence Platform

A professional football intelligence and prediction platform built for research and analysis.

## Architecture

```
football-intelligence/
├── apps/
│   ├── api/          # FastAPI backend
│   └── web/          # Next.js frontend
├── services/         # Core services
│   ├── ingestion/    # Data collectors
│   ├── prediction_engine/  # ML models
│   └── ...
├── data/             # Data storage
├── database/         # Migrations
└── docker/           # Docker configs
```

## Quick Start

### Using Docker Compose

```bash
cd football-intelligence
docker-compose up -d
```

Services:
- Frontend: http://localhost:3000
- API: http://localhost:8000
- API Docs: http://localhost:8000/docs
- PostgreSQL: localhost:5432
- Redis: localhost:6379

### Manual Setup

#### Backend

```bash
cd apps/api
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

#### Frontend

```bash
cd apps/web
npm install
npm run dev
```

## Development Phases

### Phase 0 - Foundation (Complete)
- Repository structure
- Docker Compose setup
- PostgreSQL + Redis
- FastAPI backend
- Next.js frontend

### Phase 1 - Data Research
- Data source documentation
- Source registry implementation

### Phase 2 - Historical Data
- CSV import from football-data.co.uk
- Team/competition normalization

### Phase 3-6 - Prediction Engine
- Fixture reconciliation
- Feature engine
- Baseline models (Elo, Poisson, Dixon-Coles)
- ML models (XGBoost, LightGBM)

### Phase 7-12 - Advanced Features
- Calibration
- Odds/value engine
- LongBet optimizer
- AI gateway
- Frontend dashboards

## Key Principles

1. **No fabricated data** - Only real, verified data is used
2. **No future leakage** - Models only use pre-match information
3. **Calibrated probabilities** - All probabilities are properly calibrated
4. **PASS when uncertain** - The system can decline to predict
5. **Source provenance** - Every data point is traceable

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| GET /api/health | Health check |
| GET /api/fixtures | List fixtures (filter by date) |
| GET /api/fixtures/{id} | Fixture details |
| GET /api/leagues | List competitions |
| GET /api/teams | List teams |
| GET /api/predictions | List predictions |
| GET /api/predictions/top | Top value predictions |

## Data Sources

See `docs/data-sources.md` for detailed documentation.

| Source | Status | License |
|--------|--------|---------|
| football-data.co.uk | Active | Research/Personal |
| Open Football | Evaluated | CC0 |
| Football-Data.org | Ready | Personal |

## Testing

```bash
cd apps/api
pytest tests/
```

## License Notes

This is a research platform. All data sources have their own licenses. Check individual source terms before commercial use.

---

Built with precision. Predicted with humility.
