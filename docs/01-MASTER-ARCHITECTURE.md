# 01 - Master Architecture

## Document Info
- **Version**: 1.0
- **Date**: 2026-08-29
- **Status**: APPROVED
- **Last Updated**: 2026-08-29

---

## 1. Architecture Overview

The Football Intelligence Platform follows a layered architecture with strict data flow principles.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              EXTERNAL SOURCES                                │
│   ESPN | FotMob | SofaScore | Flashscore | WhoScored | FBref | League APIs │
└─────────────────────────────────┬───────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                            INGESTION LAYER                                   │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐       │
│  │   ESPN   │ │ FotMob   │ │ SofaScore│ │ Flashscore│ │ FBref   │ ...  │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘       │
│       │             │             │             │             │              │
│       └─────────────┴─────────────┴─────────────┴─────────────┘              │
│                                    │                                         │
└────────────────────────────────────┼────────────────────────────────────────┘
                                     ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                          RAW DATA ARCHIVE (DATA LAKE)                        │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │  Source │ Endpoint │ Timestamp │ Payload │ Checksum │ Status │ MD5   │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│   Purpose: Immutable archive. Allows reconstruction of any data point.       │
└────────────────────────────────────┬────────────────────────────────────────┘
                                     │
                                     ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           NORMALIZATION LAYER                               │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  Team Names → Canonical IDs  │  Dates → UTC  │  Leagues → Canonical  │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
└────────────────────────────────────┬────────────────────────────────────────┘
                                     │
                                     ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                          CANONICAL DATABASE (PostgreSQL)                     │
│                                                                              │
│  ┌─────────┐ ┌─────────────┐ ┌───────────┐ ┌────────────┐ ┌──────────┐  │
│  │ Teams   │ │ Competitions │ │ Fixtures  │ │ MatchResults│ │ Players  │  │
│  └─────────┘ └─────────────┘ └───────────┘ └────────────┘ └──────────┘  │
│                                                                              │
│  ┌─────────┐ ┌───────────┐ ┌────────────┐ ┌─────────────┐ ┌──────────┐  │
│  │ Sources │ │ Predictions│ │ Odds       │ │ PredictionSnaps│ │ ModelReg│  │
│  └─────────┘ └───────────┘ └────────────┘ └─────────────┘ └──────────┘  │
└────────────────────────────────────┬────────────────────────────────────────┘
                                     │
                    ┌────────────────┼────────────────┐
                    ▼                ▼                ▼
          ┌─────────────────┐ ┌─────────────┐ ┌────────────────┐
          │   FEATURE STORE │ │ MODEL STORE │ │  ODDS ARCHIVE  │
          └─────────────────┘ └─────────────┘ └────────────────┘
                    │                │                │
                    └────────────────┼────────────────┘
                                     ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                          PREDICTION ENGINE                                  │
│                                                                              │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌────────────────────┐  │
│  │    ELO    │  │  POISSON   │  │  DIXON-COLE│  │   ML ENSEMBLE      │  │
│  └────────────┘  └────────────┘  └────────────┘  └────────────────────┘  │
│                                                                              │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌────────────────────┐  │
│  │CALIBRATION │  │   VALUE    │  │ DISAGREEMENT│  │   LINEUP SHOCK    │  │
│  └────────────┘  └────────────┘  └────────────┘  └────────────────────┘  │
│                                                                              │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌────────────────────┐  │
│  │  ANOMALY  │  │   EVENT    │  │  NEWS IMPACT│  │   FRESHNESS        │  │
│  └────────────┘  └────────────┘  └────────────┘  └────────────────────┘  │
└────────────────────────────────────┬────────────────────────────────────────┘
                                     │
                    ┌────────────────┼────────────────┐
                    ▼                ▼                ▼
          ┌─────────────────┐ ┌─────────────┐ ┌────────────────┐
          │ VALUE ENGINE    │ │ AI GATEWAY  │ │  LONG BET      │
          └─────────────────┘ └─────────────┘ │  OPTIMIZER     │
                                              └────────────────┘
                                     │
                                     ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                                 FRONTEND                                      │
│                                                                              │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────────┐ │
│  │Dashboard │ │  Matches  │ │Prediction│ │ LongBet  │ │  Model Lab        │ │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘ └──────────────────┘ │
│                                                                              │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────────┐ │
│  │  Sources │ │  Model   │ │  Backtest │ │  Admin   │ │  Intelligence    │ │
│  │ Monitor  │ │ Monitor  │ │          │ │          │ │  Briefing        │ │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘ └──────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Data Flow Principles

### 2.1 Immutable Raw Archive
- All ingested data is stored before transformation
- Raw payloads are never modified or deleted
- Enables complete reproducibility and audit

### 2.2 Canonical Normalization
- External IDs → Canonical IDs (team names, competition names, dates)
- All timestamps stored in UTC
- Normalization is a one-way transformation from raw

### 2.3 Feature Isolation
- Features are computed only from data available before match kickoff
- Feature Store is versioned and immutable
- No look-ahead leakage is permitted

### 2.4 Prediction Immutability
- Once generated, predictions are never modified
- New predictions create new snapshots
- All predictions reference specific model + feature versions

---

## 3. Component Responsibilities

### 3.1 Ingestion Layer
| Component | Responsibility |
|-----------|----------------|
| Source Adapters | Individual parsers for each data source |
| Rate Limiter | Per-source rate limiting |
| Retry Handler | Exponential backoff with classification |
| Raw Archiver | Immutable storage of all raw payloads |

### 3.2 Normalization Layer
| Component | Responsibility |
|-----------|----------------|
| Team Resolver | Map source team names to canonical team IDs |
| Competition Resolver | Map source competition names to canonical IDs |
| Date Normalizer | Convert all dates to UTC |
| Fixture Matcher | Match fixtures across sources |

### 3.3 Prediction Engine
| Component | Responsibility |
|-----------|----------------|
| Model Registry | Version control for all models |
| Feature Registry | Version control for all feature sets |
| Baseline Models | Elo, Poisson, Dixon-Coles |
| ML Models | XGBoost, LightGBM ensemble |
| Calibration Engine | Isotonic regression, Platt scaling |
| Value Engine | Compare model vs market probabilities |
| Disagreement Detector | Flag model consensus issues |
| Freshness Tracker | Track data age per feature |

### 3.4 Supporting Engines
| Engine | Purpose |
|--------|---------|
| Fixture Identity | Strong fixture matching across sources |
| Data Freshness | Track age of every data point |
| Lineup Shock | Detect and react to lineup changes |
| League Strength | Cross-league normalization |
| Anomaly Detection | Flag unusual patterns |
| Closing Line Value | Track prediction vs closing odds |

---

## 4. API Architecture

### 4.1 API Layers
```
EXTERNAL CLIENT (Frontend / Third-party)
          │
          ▼
┌─────────────────────────────────┐
│       API GATEWAY               │
│  Rate Limiting / Auth / Logging │
└───────────────┬─────────────────┘
                │
                ▼
┌─────────────────────────────────┐
│       ROUTER                    │
│  /fixtures /predictions /teams  │
└───────────────┬─────────────────┘
                │
                ▼
┌─────────────────────────────────┐
│       SERVICES                  │
│  FixtureService                 │
│  PredictionService              │
│  OddsService                    │
│  LongBetService                 │
│  BacktestService                │
└───────────────┬─────────────────┘
                │
                ▼
┌─────────────────────────────────┐
│       REPOSITORIES              │
│  FixtureRepository              │
│  PredictionRepository           │
│  OddsRepository                 │
│  ModelRepository                │
└───────────────┬─────────────────┘
                │
                ▼
┌─────────────────────────────────┐
│       DATABASE                  │
│  PostgreSQL + Redis Cache       │
└─────────────────────────────────┘
```

### 4.2 Core API Endpoints

#### Fixtures
```
GET  /api/v1/fixtures                    # List with filters
GET  /api/v1/fixtures/{id}              # Single fixture
GET  /api/v1/fixtures/{id}/sources      # Source mappings
GET  /api/v1/fixtures/{id}/data         # All data for fixture
GET  /api/v1/fixtures/by-date/{date}   # Fixtures on date
```

#### Predictions
```
GET  /api/v1/predictions                 # List with filters
GET  /api/v1/predictions/{id}            # Single prediction
GET  /api/v1/predictions/{id}/audit     # Audit trail
GET  /api/v1/predictions/{id}/snapshots # All snapshots
GET  /api/v1/predictions/top             # Top signals
POST /api/v1/predictions/generate         # Trigger generation
```

#### Markets
```
GET  /api/v1/markets                    # List all markets
GET  /api/v1/markets/{code}/stats       # Market performance
GET  /api/v1/markets/{code}/reliability # Reliability scores
```

#### LongBet
```
GET  /api/v1/longbets                   # List combinations
GET  /api/v1/longbets/{id}             # Single combination
POST /api/v1/longbets/generate          # Generate new slips
GET  /api/v1/longbets/{id}/simulation  # Monte Carlo results
```

#### Models
```
GET  /api/v1/models                     # List models
GET  /api/v1/models/{id}               # Model details
GET  /api/v1/models/{id}/performance   # Performance metrics
GET  /api/v1/models/{id}/backtest      # Backtest results
POST /api/v1/models/champion            # Champion challenger
```

#### System
```
GET  /api/v1/health                    # Health check
GET  /api/v1/health/sources            # Source health
GET  /api/v1/intelligence/briefing     # Daily briefing
GET  /api/v1/intelligence/conflicts    # Data conflicts
```

---

## 5. Data Storage Strategy

### 5.1 PostgreSQL (Canonical Database)
- Primary data store
- ACID transactions
- Complex queries
- Foreign key relationships
- Full-text search

### 5.2 Redis (Cache + Real-time)
- Fixture caching (5 min TTL)
- Session storage
- Rate limiting counters
- Real-time data locks
- Job queues

### 5.3 PostgreSQL JSONB (Flexible Data)
- Raw source payloads
- Dynamic feature vectors
- Prediction metadata
- Audit logs

### 5.4 File Storage (S3-compatible)
- Trained model files
- Historical exports
- Daily archives
- Backtest results

---

## 6. Deployment Architecture

### 6.1 Development (Localhost)
```
┌─────────────┐
│  Next.js    │ :3000
└──────┬──────┘
       │ HTTP
       ▼
┌─────────────┐
│  FastAPI    │ :8000
└──────┬──────┘
       │
       ├──▶ PostgreSQL :5432
       ├──▶ Redis :6379
       └──▶ Workers (Celery)
```

### 6.2 Production (Future)
```
┌─────────────────────────────────────────────────┐
│                   LOAD BALANCER                   │
└───────────────────────┬─────────────────────────┘
                        │
         ┌──────────────┼──────────────┐
         ▼              ▼              ▼
   ┌──────────┐  ┌──────────┐  ┌──────────┐
   │  Web x2  │  │  API x2  │  │Workers x2│
   └──────────┘  └──────────┘  └──────────┘
         │              │              │
         └──────────────┼──────────────┘
                        │
         ┌──────────────┼──────────────┐
         ▼              ▼              ▼
   ┌──────────┐  ┌──────────┐  ┌──────────┐
   │PostgreSQL│  │  Redis   │  │    S3    │
   │ Primary  │  │ Cluster  │  │ Storage  │
   │  +Replica│  │          │  │          │
   └──────────┘  └──────────┘  └──────────┘
```

---

## 7. Technology Stack

| Layer | Technology | Purpose |
|-------|------------|---------|
| Frontend | Next.js 14, TypeScript, Tailwind | UI |
| Backend | FastAPI, Python 3.11+ | API |
| Database | PostgreSQL 16 | Primary store |
| Cache | Redis 7 | Cache, queues |
| ML | scikit-learn, XGBoost, LightGBM | Predictions |
| Queue | Celery + Redis | Background jobs |
| Search | PostgreSQL Full-Text | Fixture search |
| Storage | Local filesystem (S3-compatible) | Models, exports |
| Container | Docker + Docker Compose | Dev environment |

---

## 8. Non-Negotiable Rules

1. **No future-data leakage** - Features only use pre-match data
2. **No prediction modification** - All predictions are immutable snapshots
3. **No model versioning violations** - Every prediction links to specific version
4. **No source fabrication** - Missing data is NULL, never invented
5. **No automatic model replacement** - Champion/challenger requires validation
6. **No automatic betting** - Platform is analysis only
7. **No hardcoded API keys** - All credentials in environment
8. **No unrestricted scraping** - Sources must be registered and permitted

---

## 9. Document History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-08-29 | System | Initial architecture |

---

## 10. Related Documents

- [02-Data-Source-And-Licensing.md](02-Data-Source-And-Licensing.md)
- [03-Database-Schema.md](03-Database-Schema.md)
- [09-Fixture-Reconciliation.md](09-Fixture-Reconciliation.md)
- [10-Data-Quality-Spec.md](10-Data-Quality-Spec.md)
