# Data Sources Documentation

## Overview

Every data source must be registered and documented before use. This document outlines initial data sources and their licensing status.

---

## Initial Data Source Registry

### 1. football-data.co.uk

| Field | Value |
|-------|-------|
| **Name** | football-data.co.uk |
| **URL** | https://www.football-data.co.uk/ |
| **Type** | Historical Dataset (CSV) |
| **Access Type** | OPEN_DATASET |
| **License Status** | Research/Personal Use - Check website for current terms |

**Coverage:**
- Premier League (1993-present)
- Championship (2004-present)
- League One (2004-present)
- League Two (2004-present)
- Scottish Premier League (1993-present)
- La Liga (2005-present)
- Serie A (2005-present)
- Bundesliga (2005-present)
- Ligue 1 (2005-present)
- Eredivisie (2005-present)
- Primeira Liga (2005-present)
- Belgian Pro League (2005-present)

**Data Available:**
- Match results
- Betting odds (closing lines)
- Basic match statistics
- Home/away goals, shots, corners, cards, fouls

**Status:** TO BE IMPORTED
**Automation:** READY (CSV download + import script)

---

### 2. Open Football (GitHub)

| Field | Value |
|-------|-------|
| **Name** | openfootball |
| **URL** | https://github.com/footballcsv |
| **Type** | Open Dataset (CSV/JSON) |
| **Access Type** | OPEN_DATASET |
| **License Status** | CC0 or Public Domain |

**Coverage:**
- Major European leagues
- World Cup
- European Championship
- Various national cups

**Status:** TO BE EVALUATED
**Automation:** NOT TESTED

---

### 3. Football-Data.org API

| Field | Value |
|-------|-------|
| **Name** | Football-Data.org |
| **URL** | https://www.football-data.org/ |
| **Type** | REST API |
| **Access Type** | FREE_API (Limited) |
| **License Status** | Free tier for personal use |
| **API Key Required** | Yes |

**Coverage (Free Tier):**
- Premier League
- La Liga
- Bundesliga
- Serie A
- Ligue 1
- Eredivisie
- Championship
- Brazilian Serie A
- Portuguese Primeira Liga
- Scottish Premiership
- Turkish Super Lig
- Argentine Primera Division

**Data Available:**
- Fixtures
- Match results
- Standings
- Team information

**Limitations:**
- Free tier covers only 12 competitions
- Delayed scores
- No detailed statistics in free tier

**Status:** REGISTERED (API key required)
**Automation:** READY (with API key)

---

### 4. TheSportsDB (Free Tier)

| Field | Value |
|-------|-------|
| **Name** | TheSportsDB |
| **URL** | https://www.thesportsdb.com/ |
| **Type** | REST API |
| **Access Type** | FREE_API |
| **License Status** | Free tier for personal/non-commercial use |

**Coverage:**
- International leagues
- Teams
- Players
- Events

**Status:** TO BE EVALUATED
**Automation:** NOT TESTED

---

### 5. API-Football (RapidAPI)

| Field | Value |
|-------|-------|
| **Name** | API-Football |
| **URL** | https://www.api-football.com/ |
| **Type** | REST API |
| **Access Type** | PAID_API |
| **License Status** | Commercial - Requires subscription |

**Coverage:**
- 1000+ leagues
- Detailed statistics
- Livescores
- Injuries
- Lineups

**Status:** BLOCKED (Requires paid subscription)
**Automation:** NOT TESTED

---

### 6. Odds API

| Field | Value |
|-------|-------|
| **Name** | The Odds API |
| **URL** | https://the-odds-api.com/ |
| **Type** | REST API |
| **Access Type** | FREE_API (Limited) |
| **License Status** | Free tier available |

**Coverage:**
- Major bookmakers
- Multiple markets
- Historical odds

**Status:** TO BE EVALUATED
**Automation:** NOT TESTED

---

## Source Evaluation Checklist

Before implementing any collector:

- [ ] Check terms of service
- [ ] Check robots.txt / access policy
- [ ] Check API availability
- [ ] Check licensing (personal/commercial)
- [ ] Verify storage is permitted
- [ ] Record result in `data_sources` table
- [ ] Never scrape restricted sources

---

## Source Fallback Strategy

```
FIXTURES
  Source A (Primary)
    ↓ failure
  Source B (Secondary)
    ↓ failure
  Source C (Tertiary)
    ↓ failure
  Cached Previous Data
    ↓ failure
  UNKNOWN
```

---

## Data Quality Labels

| Label | Meaning |
|-------|---------|
| A+ | Multiple verified sources, complete data |
| A | Verified source, complete data |
| B | Single source, mostly complete |
| C | Limited sources, some gaps |
| D | Poor coverage, significant gaps |
| INSUFFICIENT | Not enough data for prediction |

---

## NEVER

- Automatically scrape restricted sources
- Store data from prohibited sources
- Assume public = free to scrape
- Ignore robots.txt
- Violate terms of service
