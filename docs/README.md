# Football Intelligence Platform - Documentation

## Architecture & Design Documents

| # | Document | Description |
|---|----------|-------------|
| 01 | [Master Architecture](01-MASTER-ARCHITECTURE.md) | System architecture, data flow, API design |
| 02 | [Data Source and Licensing](02-DATA-SOURCE-AND-LICENSING.md) | Data sources, licenses, fallback strategy |
| 03 | [Database Schema](03-DATABASE-SCHEMA.md) | Complete database schema with ERD |
| 04 | [Prediction Engine Spec](04-PREDICTION-ENGINE-SPEC.md) | Models, ensemble, calibration, confidence |
| 05 | [Market Specification](05-MARKET-SPECIFICATION.md) | All markets, reliability scoring |
| 06 | [LongBet Optimizer](06-LONGBET-OPTIMIZER.md) | Accumulator optimization, correlation engine |
| 07 | [AI Integration](07-AI-INTEGRATION.md) | AI gateway, providers, context building |
| 08 | [Backtesting Spec](08-BACKTESTING-SPEC.md) | Walk-forward validation, metrics |
| 09 | [Fixture Reconciliation](09-FIXTURE-RECONCILIATION.md) | Cross-source fixture matching |
| 10 | [Data Quality Spec](10-DATA-QUALITY-SPEC.md) | Quality dimensions, freshness tracking |
| 11 | [Model Governance](11-MODEL-GOVERNANCE.md) | Model lifecycle, champion/challenger |
| 12 | [Implementation Roadmap](12-IMPLEMENTATION-ROADMAP.md) | Phases, milestones, timeline |
| 13 | [Security Spec](13-SECURITY-SPEC.md) | API keys, validation, CORS |
| 14 | [Testing Spec](14-TESTING-SPEC.md) | Test layers, critical tests |
| 15 | [Localhost Setup](15-LOCALHOST-SETUP.md) | Docker setup, troubleshooting |

## Quick Links

- [Setup Guide](15-LOCALHOST-SETUP.md) - Get started
- [Architecture](01-MASTER-ARCHITECTURE.md) - System overview
- [Roadmap](12-IMPLEMENTATION-ROADMAP.md) - What's next

## Core Principles

1. **No fabricated data** - Missing = NULL
2. **No future leakage** - Pre-match only
3. **No prediction modification** - Immutable snapshots
4. **PASS when uncertain** - Decline to predict
5. **Source provenance** - Every data point traceable
6. **Champion/Challenger** - No automatic model replacement
7. **Analysis only** - No automatic betting

## Tech Stack

- **Backend**: FastAPI + Python 3.11
- **Frontend**: Next.js 14 + TypeScript
- **Database**: PostgreSQL 16
- **Cache**: Redis 7
- **ML**: scikit-learn, XGBoost, LightGBM
