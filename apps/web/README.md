# Football Intelligence Platform

**Live at:** http://localhost:3000

## Quick Start (30 seconds)

```bash
# Start the platform
start.bat
```

Or manually:

```bash
node server.cjs     # API on :3002
node serve.cjs      # Frontend on :3000
```

Then open **http://localhost:3000** in your browser.

## What's Running

| Service | Port | URL |
|---------|------|-----|
| Frontend | 3000 | http://localhost:3000 |
| API | 3002 | http://localhost:3002/api |

## Today's Match Day (29 Aug 2026)

13 fixtures across 7 leagues:
- Premier League (4)
- La Liga (2)  
- Serie A (2)
- Bundesliga (2)
- Ligue 1, Primeira Liga, Eredivisie (1 each)

## AI Gateway

Routes to free OpenRouter models with automatic fallback:
- `minimax/minimax-m3:free` (primary)
- `minimax/minimax-m2.7:free`
- `nvidia/nemotron-3.5-lightning:free`
- `google/gemma-4-26b-a4b-it:free`
- `nvidia/nemotron-3-super-120b-a12b:free`

## API Endpoints

- `GET  /api/system/health` - System health
- `GET  /api/fixtures` - All today's fixtures
- `GET  /api/pipeline/daily` - Run daily predictions
- `GET  /api/value` - Value bet opportunities
- `GET  /api/longbets` - LongBet slip generator
- `GET  /api/ai/health` - AI gateway status
- `POST /api/ai/chat` - AI analysis (body: {message, task_type})

## Tech Stack

- **Frontend**: Vanilla HTML + Tailwind CDN (instant load)
- **API**: Pure Node.js HTTP server (no Python startup delay)
- **Models**: Elo + Poisson + Dixon-Coles ensemble
- **AI**: OpenRouter with multi-model fallback
