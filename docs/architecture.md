# Architecture Overview

## System Architecture

```
┌─────────────────────────────────────────────────────────┐
│                   Frontend (Next.js)                     │
│  Football Intelligence Terminal - Dashboard, Match Pages │
└──────────────────────┬──────────────────────────────────┘
                       │ REST API
┌──────────────────────┴──────────────────────────────────┐
│                   Backend (FastAPI)                      │
│  ┌──────────────────────────────────────────────────┐   │
│  │              API Layer                            │   │
│  │  /api/fixtures  /api/predictions  /api/leagues  │   │
│  └──────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────┐   │
│  │           Service Layer                           │   │
│  │  Ingestion | Normalization | Prediction | Odds   │   │
│  └──────────────────────────────────────────────────┘   │
└──────────────────────┬──────────────────────────────────┘
                       │
       ┌───────────────┼───────────────┐
       │               │               │
┌──────┴────┐  ┌───────┴────┐  ┌──────┴────┐
│ PostgreSQL│  │   Redis    │  │  Workers  │
│  Database │  │   Cache    │  │  (Celery) │
└───────────┘  └────────────┘  └───────────┘
```

## Data Flow

```
Data Sources → Collectors → Normalization → Storage
                                              ↓
Fixtures ← Reconciliation ← Canonical DB ←─┘
   ↓
Feature Engine → Historical Features
   ↓
Prediction Models (Elo, Poisson, ML)
   ↓
Calibration → Probabilities
   ↓
Odds Engine → Value Calculation
   ↓
LongBet Optimizer → Daily Output
   ↓
AI Gateway → Explanations
```

## Service Responsibilities

### Ingestion
- Collect data from permitted sources
- Rate limiting, retries, error handling
- Raw data storage

### Normalization
- Convert raw data to canonical format
- Team/competition alias resolution
- Date/time standardization to UTC

### Fixture Resolver
- Match fixtures across sources
- Create canonical fixture records
- Handle conflicts and confidence scoring

### Feature Engine
- Build rolling features
- Lookback windows
- Time-of-availability tracking

### Prediction Engine
- Baseline models (Elo, Poisson, Dixon-Coles)
- ML models (XGBoost, LightGBM)
- Ensemble and calibration

### Odds Engine
- Collect odds data
- Calculate implied probabilities
- Find value vs market

### Optimizer
- Build LongBet combinations
- Calculate correlations
- Monte Carlo simulation

### Backtesting
- Walk-forward validation
- Performance metrics
- Model comparison

### AI Gateway
- Provider abstraction
- Quota management
- Match explanations

## Data Integrity Rules

1. **No future data leakage** - Features only use pre-match data
2. **No fabricated values** - Missing = NULL, not 0
3. **Source provenance** - Every record traceable
4. **Reproducibility** - Same inputs = same outputs

## Security

- API keys in environment variables
- Database credentials never exposed
- CORS configured for localhost only
- Input validation via Pydantic
- SQL injection protection via SQLAlchemy ORM
