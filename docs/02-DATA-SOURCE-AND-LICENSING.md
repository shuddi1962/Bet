# 02 - Data Source and Licensing

## Document Info
- **Version**: 1.0
- **Date**: 2026-08-29
- **Status**: APPROVED
- **Last Updated**: 2026-08-29

---

## 1. Data Source Policy

### 1.1 Core Principle
**Every data source must be registered, evaluated, and approved before use.**

No automated collection begins without:
1. License status verified
2. Terms of service reviewed
3. Access type classified
4. Automation status assigned
5. Entry created in `data_sources` table

### 1.2 Source Classification

| Access Type | Description | Automation Allowed |
|-------------|-------------|-------------------|
| `OPEN_DATASET` | Public datasets, CC0, public domain | Yes |
| `PUBLIC_API` | Public APIs with no key required | Yes |
| `FREE_API` | Free tier APIs with key | Yes (with key) |
| `PAID_API` | Paid subscription required | No (without key) |
| `LICENSED_FEED` | Licensed data feed | Yes (with license) |
| `PERMITTED_WEB` | Web scraping permitted by ToS | Limited |
| `RESTRICTED_WEB` | ToS prohibits scraping | No |
| `UNKNOWN` | Not yet evaluated | No |

### 1.3 License Status

| Status | Commercial Use | Redistribution | Attribution Required |
|--------|---------------|----------------|---------------------|
| `OPEN` | Yes | Yes | No |
| `CC0` | Yes | Yes | No |
| `CC_BY` | Yes | Yes | Yes |
| `RESEARCH_ONLY` | No | No | Yes |
| `PERSONAL_USE` | No | No | Yes |
| `COMMERCIAL_ALLOWED` | Yes | Varies | Yes |
| `REQUIRES_LICENSE` | Case-by-case | No | Yes |
| `UNKNOWN` | No | No | Unknown |

---

## 2. Data Source Registry

### 2.1 Schema

```sql
CREATE TABLE data_sources (
    id SERIAL PRIMARY KEY,
    name VARCHAR(200) UNIQUE NOT NULL,
    type VARCHAR(50) NOT NULL,
    base_url VARCHAR(500),
    access_type VARCHAR(50) DEFAULT 'UNKNOWN',
    license_status VARCHAR(50) DEFAULT 'UNKNOWN',
    automation_status VARCHAR(50) DEFAULT 'NOT_TESTED',
    rate_limit VARCHAR(100),
    coverage TEXT,
    historical_coverage TEXT,
    commercial_use BOOLEAN DEFAULT FALSE,
    redistribution_allowed BOOLEAN DEFAULT FALSE,
    enabled BOOLEAN DEFAULT FALSE,
    priority INTEGER DEFAULT 100,
    last_success TIMESTAMP WITH TIME ZONE,
    last_failure TIMESTAMP WITH TIME ZONE,
    failure_count INTEGER DEFAULT 0,
    notes TEXT,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);
```

### 2.2 Source Priority

```
PRIORITY 1: Official / Primary
PRIORITY 2: Licensed / Reliable
PRIORITY 3: Free / Verified
PRIORITY 4: Supplementary
PRIORITY 5: Experimental
```

---

## 3. Evaluated Data Sources

### 3.1 football-data.co.uk

| Field | Value |
|-------|-------|
| **Name** | football-data.co.uk |
| **URL** | https://www.football-data.co.uk/ |
| **Type** | Historical CSV Dataset |
| **Access Type** | `OPEN_DATASET` |
| **License Status** | `RESEARCH_ONLY` |
| **Automation Status** | `READY` |
| **Priority** | 1 |
| **Enabled** | Yes |

**Coverage:**
- Premier League (1993-2026)
- Championship (2004-2026)
- La Liga (2005-2026)
- Serie A (2005-2026)
- Bundesliga (2005-2026)
- Ligue 1 (2005-2026)
- Eredivisie (2005-2026)
- Primeira Liga (2005-2026)
- Belgian Pro League (2005-2026)

**Data Available:**
- Match results (full-time, half-time)
- Betting odds (multiple bookmakers, opening/closing)
- Match statistics (shots, corners, cards, fouls)
- Referee information

**Limitations:**
- Personal/research use only
- No redistribution
- Check current license before commercial use

**Implementation Status:** Active - Primary historical source

---

### 3.2 Open Football (GitHub)

| Field | Value |
|-------|-------|
| **Name** | openfootball |
| **URL** | https://github.com/footballcsv |
| **Type** | Open Dataset (CSV) |
| **Access Type** | `OPEN_DATASET` |
| **License Status** | `CC0` (Public Domain) |
| **Automation Status** | `NOT_TESTED` |
| **Priority** | 2 |
| **Enabled** | No |

**Coverage:**
- Major European leagues
- World Cup
- European Championship
- Various national cups

**Data Available:**
- Match results
- League standings

**Limitations:**
- Verify completeness per league
- Some leagues may have gaps

**Implementation Status:** Pending evaluation

---

### 3.3 Football-Data.org API

| Field | Value |
|-------|-------|
| **Name** | Football-Data.org |
| **URL** | https://www.football-data.org/ |
| **Type** | REST API |
| **Access Type** | `FREE_API` |
| **License Status** | `PERSONAL_USE` |
| **Automation Status** | `READY` |
| **Priority** | 3 |
| **Enabled** | No (API key required) |

**Coverage (Free Tier - 12 competitions):**
- Premier League
- La Liga
- Bundesliga
- Serie A
- Ligue 1
- Eredivisie
- Championship
- Scottish Premiership
- Portuguese Primeira Liga
- Turkish Super Lig
- Brazilian Serie A
- Argentine Primera Division

**Data Available:**
- Fixtures
- Match results
- League standings
- Team information

**Limitations:**
- Personal use only
- Free tier: 10 requests/minute
- No historical data in free tier
- Delayed scores

**Implementation Status:** Ready - requires API key

---

### 3.4 TheSportsDB

| Field | Value |
|-------|-------|
| **Name** | TheSportsDB |
| **URL** | https://www.thesportsdb.com/ |
| **Type** | REST API |
| **Access Type** | `FREE_API` |
| **License Status** | `PERSONAL_USE` |
| **Automation Status** | `NOT_TESTED` |
| **Priority** | 5 |
| **Enabled** | No |

**Coverage:**
- International leagues
- Teams
- Players
- Events

**Data Available:**
- Team logos, badges
- League information
- Player details

**Limitations:**
- Free tier for personal use
- Limited statistics

**Implementation Status:** Not tested

---

### 3.5 The Odds API

| Field | Value |
|-------|-------|
| **Name** | The Odds API |
| **URL** | https://the-odds-api.com/ |
| **Type** | REST API |
| **Access Type** | `FREE_API` |
| **License Status** | `PERSONAL_USE` |
| **Automation Status** | `NOT_TESTED` |
| **Priority** | 4 |
| **Enabled** | No |

**Coverage:**
- 70+ sportsbooks
- Major leagues and sports
- Multiple markets

**Data Available:**
- Pre-match odds
- Historical odds (paid tier)

**Limitations:**
- Free tier: 500 requests/month
- Historical odds require paid tier

**Implementation Status:** Not tested - good for odds comparison

---

### 3.6 ESPN

| Field | Value |
|-------|-------|
| **Name** | ESPN |
| **URL** | https://www.espn.com/ |
| **Type** | Website |
| **Access Type** | `RESTRICTED_WEB` |
| **License Status** | `UNKNOWN` |
| **Automation Status** | `BLOCKED` |
| **Priority** | N/A |
| **Enabled** | No |

**Status:** Do NOT scrape. Terms of service prohibit automated collection.

---

### 3.7 FotMob

| Field | Value |
|-------|-------|
| **Name** | FotMob |
| **URL** | https://www.fotmob.com/ |
| **Type** | Website/App |
| **Access Type** | `RESTRICTED_WEB` |
| **License Status** | `UNKNOWN` |
| **Automation Status** | `BLOCKED` |
| **Priority** | N/A |
| **Enabled** | No |

**Status:** Do NOT scrape. Check for public API availability.

---

### 3.8 SofaScore

| Field | Value |
|-------|-------|
| **Name** | SofaScore |
| **URL** | https://www.sofascore.com/ |
| **Type** | Website/App |
| **Access Type** | `RESTRICTED_WEB` |
| **License Status** | `UNKNOWN` |
| **Automation Status** | `BLOCKED` |
| **Priority** | N/A |
| **Enabled** | No |

**Status:** Do NOT scrape. Check for API availability.

---

### 3.9 WhoScored

| Field | Value |
|-------|-------|
| **Name** | WhoScored |
| **URL** | https://www.whoscored.com/ |
| **Type** | Website |
| **Access Type** | `RESTRICTED_WEB` |
| **License Status** | `UNKNOWN` |
| **Automation Status** | `BLOCKED` |
| **Priority** | N/A |
| **Enabled** | No |

**Status:** Do NOT scrape. Extensive statistics but restricted access.

---

### 3.10 FBref

| Field | Value |
|-------|-------|
| **Name** | FBref |
| **URL** | https://fbref.com/ |
| **Type** | Website |
| **Access Type** | `PERMITTED_WEB` (limited) |
| **License Status** | `CC_BY` (inferred) |
| **Automation Status** | `NOT_TESTED` |
| **Priority** | 3 |
| **Enabled** | No |

**Coverage:**
- Comprehensive match statistics
- Advanced metrics (xG, etc.)
- Historical data

**Data Available:**
- Detailed match statistics
- Player statistics
- Team statistics

**Implementation Status:** Evaluate terms - may be permissible for personal research

---

### 3.11 Transfermarkt

| Field | Value |
|-------|-------|
| **Name** | Transfermarkt |
| **URL** | https://www.transfermarkt.com/ |
| **Type** | Website |
| **Access Type** | `RESTRICTED_WEB` |
| **License Status** | `UNKNOWN` |
| **Automation Status** | `BLOCKED` |
| **Priority** | N/A |
| **Enabled** | No |

**Status:** Do NOT scrape. Heavily protected.

---

## 4. Source Fallback Strategy

### 4.1 Per Data Type

```
FIXTURES
  football-data.org API (Primary)
  ↓ failure
  football-data.co.uk (Secondary)
  ↓ failure
  openfootball (Tertiary)
  ↓ failure
  Cached previous fixture data
  ↓ failure
  FLAGGED: UNKNOWN FIXTURE
```

```
RESULTS
  football-data.co.uk (Primary - complete)
  ↓ failure
  football-data.org API (Secondary)
  ↓ failure
  openfootball (Tertiary)
  ↓ failure
  Cached previous result
  ↓ failure
  FLAGGED: UNKNOWN RESULT
```

```
ODDS
  The Odds API (Primary)
  ↓ failure
  football-data.co.uk closing odds (Secondary)
  ↓ failure
  FLAGGED: NO ODDS AVAILABLE
```

### 4.2 Failure Classification

| Error Type | Retry | Log |
|------------|-------|-----|
| `TIMEOUT` | Yes (3x) | Warning |
| `RATE_LIMIT` | Yes (exponential backoff) | Warning |
| `AUTH_ERROR` | No | Error |
| `NOT_FOUND` | No | Info |
| `SERVER_ERROR` | Yes (3x) | Error |
| `INVALID_RESPONSE` | Yes (2x) | Error |
| `PARSING_ERROR` | Yes (2x) | Error |
| `LICENSE_BLOCK` | No | Critical |

---

## 5. Source-Specific Collectors

### 5.1 Collector Architecture

```
collectors/
├── base.py                 # Abstract base class
├── football_data_uk/
│   ├── __init__.py
│   ├── collector.py        # CSV download + parse
│   └── parser.py           # CSV normalization
├── football_data_org/
│   ├── __init__.py
│   ├── collector.py        # API client
│   └── parser.py           # JSON normalization
├── openfootball/
│   ├── __init__.py
│   ├── collector.py        # GitHub data fetch
│   └── parser.py           # CSV normalization
├── odds_api/
│   ├── __init__.py
│   ├── collector.py        # API client
│   └── parser.py           # Odds normalization
└── README.md              # Collector documentation
```

### 5.2 Base Collector Interface

```python
class DataCollector(ABC):
    source_name: str = "base"
    source_id: int = None

    async def fetch(self, **kwargs) -> CollectorResponse:
        """Fetch raw data from source"""
        pass

    def normalize(self, raw_data: Any) -> Dict[str, Any]:
        """Convert to canonical format"""
        pass

    def validate(self, data: Dict[str, Any]) -> bool:
        """Validate normalized data"""
        pass

    async def store(self, data: Dict[str, Any]) -> bool:
        """Store to raw archive"""
        pass
```

---

## 6. Data Freshness Requirements

| Data Type | Target Freshness | Max Age | Alert Threshold |
|-----------|------------------|---------|-----------------|
| Fixtures (48h+) | 24 hours | 48 hours | 36 hours |
| Fixtures (24h-) | 6 hours | 6 hours | 4 hours |
| Lineups | 1 hour | 2 hours | 1.5 hours |
| Injuries | 24 hours | 48 hours | 36 hours |
| Odds | 5 minutes | 30 minutes | 15 minutes |
| Results | 2 hours | 4 hours | 3 hours |
| Statistics | 2 hours | 4 hours | 3 hours |

---

## 7. Documentation Requirements

For each source, document:

1. **Legal Review**
   - License type
   - Commercial use allowed
   - Redistribution allowed
   - Attribution requirements
   - Link to license/terms

2. **Technical Review**
   - API availability
   - Data format
   - Rate limits
   - Authentication requirements
   - Historical coverage

3. **Operational Review**
   - Reliability score (0-100)
   - Freshness score (0-100)
   - Coverage score (0-100)
   - Historical depth

4. **Implementation Plan**
   - Automation status
   - Priority
   - Dependencies
   - Estimated effort

---

## 8. Document History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-08-29 | System | Initial source registry |

---

## 9. Related Documents

- [01-MASTER-ARCHITECTURE.md](01-MASTER-ARCHITECTURE.md)
- [09-Fixture-Reconciliation.md](09-Fixture-Reconciliation.md)
- [10-Data-Quality-Spec.md](10-Data-Quality-Spec.md)
