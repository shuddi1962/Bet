# 03 - Database Schema

## Document Info
- **Version**: 1.0
- **Date**: 2026-08-29
- **Status**: APPROVED
- **Last Updated**: 2026-08-29

---

## 1. Schema Overview

The database schema follows these principles:

1. **Normalization**: Canonical entity tables for teams, competitions, fixtures
2. **Audit Trail**: All records include `created_at`, `updated_at`
3. **Immutability**: Predictions and results are never updated, only new records
4. **Provenance**: Raw source references on all ingested data
5. **Versioning**: Model and feature versions on all predictions

---

## 2. Entity Relationship Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              DATA SOURCES                                    │
│  data_sources ──────────────────────────────────────────────────────────── │
│       │                                                                  │
│       │ references                                                         │
│       ▼                                                                  │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │                          TEAMS                                        │  │
│  │  teams ────────────────────────────────────────────────────────────  │  │
│  │       │                                                              │  │
│  │       ├──► team_aliases (multiple names per team)                    │  │
│  │       │                                                              │  │
│  │       │ references                                                    │  │
│  │       ▼                                                              │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │                       COMPETITIONS                                   │  │
│  │  competitions ────────────────────────────────────────────────────  │  │
│  │       │                                                              │  │
│  │       ├──► competition_aliases                                       │  │
│  │       ├──► seasons                                                   │  │
│  │       │                                                              │  │
│  │       │ references                                                    │  │
│  │       ▼                                                              │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │                         FIXTURES                                     │  │
│  │  fixtures ────────────────────────────────────────────────────────  │  │
│  │       │                                                              │  │
│  │       ├──► fixture_sources (multiple sources per fixture)           │  │
│  │       ├──► match_results (one result per fixture)                   │  │
│  │       │        │                                                      │  │
│  │       │        ├──► match_events                                     │  │
│  │       │        └──► match_stats                                      │  │
│  │       │                                                              │  │
│  │       ├──► prediction_snapshots                                      │  │
│  │       │        │                                                      │  │
│  │       │        └──► prediction_snapshot_values                        │  │
│  │       │                                                              │  │
│  │       └──► odds_records                                              │  │
│  │                │                                                      │  │
│  │                └──► odds_snapshots                                   │  │
│  │                                                                      │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │                      PREDICTIONS                                     │  │
│  │  predictions ─────────────────────────────────────────────────────  │  │
│  │       │                                                              │  │
│  │       ├──► prediction_snapshots (historical versions)                │  │
│  │       ├──► prediction_evaluations (post-match)                      │  │
│  │       │                                                              │  │
│  │       └──► prediction_locks (immutable at kickoff)                   │  │
│  │                                                                      │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │                       MODEL REGISTRY                                  │  │
│  │  model_versions ────────────────────────────────────────────────    │  │
│  │       │                                                              │  │
│  │       ├──► model_performance (metrics over time)                     │  │
│  │       └──► model_backtests (historical runs)                         │  │
│  │                                                                      │  │
│  │  feature_sets ────────────────────────────────────────────────       │  │
│  │       │                                                              │  │
│  │       └──► feature_set_features                                     │  │
│  │                                                                      │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │                        MARKETS                                       │  │
│  │  markets ──────────────────────────────────────────────────────     │  │
│  │       │                                                              │  │
│  │       └──► market_performance (reliability tracking)                 │  │
│  │                                                                      │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │                       PLAYERS                                         │  │
│  │  players ──────────────────────────────────────────────────────     │  │
│  │       │                                                              │  │
│  │       ├──► player_aliases                                           │  │
│  │       ├──► player_injuries                                          │  │
│  │       └──► player_transfers                                         │  │
│  │                                                                      │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │                     LINEUPS                                           │  │
│  │  lineups ──────────────────────────────────────────────────────     │  │
│  │       │                                                              │  │
│  │       └──► lineup_players                                            │  │
│  │                                                                      │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Core Tables

### 3.1 data_sources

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
    reliability_score INTEGER,
    freshness_score INTEGER,
    coverage_score INTEGER,
    last_success TIMESTAMP WITH TIME ZONE,
    last_failure TIMESTAMP WITH TIME ZONE,
    failure_count INTEGER DEFAULT 0,
    notes TEXT,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_data_sources_enabled ON data_sources(enabled);
CREATE INDEX idx_data_sources_priority ON data_sources(priority);
```

### 3.2 teams

```sql
CREATE TABLE teams (
    id SERIAL PRIMARY KEY,
    canonical_name VARCHAR(200) NOT NULL,
    short_name VARCHAR(50) NOT NULL,
    country VARCHAR(100) NOT NULL,
    city VARCHAR(100),
    venue_name VARCHAR(200),
    venue_city VARCHAR(100),
    logo_url VARCHAR(500),
    founded_year INTEGER,
    active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(canonical_name)
);

CREATE INDEX idx_teams_country ON teams(country);
CREATE INDEX idx_teams_canonical ON teams(canonical_name);
CREATE INDEX idx_teams_active ON teams(active);
```

### 3.3 team_aliases

```sql
CREATE TABLE team_aliases (
    id SERIAL PRIMARY KEY,
    team_id INTEGER NOT NULL REFERENCES teams(id) ON DELETE CASCADE,
    alias VARCHAR(200) NOT NULL,
    source_id INTEGER REFERENCES data_sources(id),
    confidence FLOAT DEFAULT 1.0,
    is_primary BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(team_id, alias)
);

CREATE INDEX idx_team_aliases_alias ON team_aliases(alias);
CREATE INDEX idx_team_aliases_team ON team_aliases(team_id);
```

### 3.4 competitions

```sql
CREATE TABLE competitions (
    id SERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    short_name VARCHAR(50) NOT NULL,
    country VARCHAR(100) NOT NULL,
    tier VARCHAR(20) DEFAULT 'tier_3',
    competition_type VARCHAR(20) DEFAULT 'league',
    logo_url VARCHAR(500),
    external_api_id VARCHAR(200),
    active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(name, country)
);

CREATE INDEX idx_competitions_country ON competitions(country);
CREATE INDEX idx_competitions_tier ON competitions(tier);
CREATE INDEX idx_competitions_active ON competitions(active);
```

### 3.5 competition_aliases

```sql
CREATE TABLE competition_aliases (
    id SERIAL PRIMARY KEY,
    competition_id INTEGER NOT NULL REFERENCES competitions(id) ON DELETE CASCADE,
    alias VARCHAR(200) NOT NULL,
    source_id INTEGER REFERENCES data_sources(id),
    created_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(competition_id, alias)
);

CREATE INDEX idx_comp_aliases_alias ON competition_aliases(alias);
```

### 3.6 seasons

```sql
CREATE TABLE seasons (
    id SERIAL PRIMARY KEY,
    competition_id INTEGER NOT NULL REFERENCES competitions(id) ON DELETE CASCADE,
    year INTEGER NOT NULL,
    name VARCHAR(100) NOT NULL,
    start_date DATE,
    end_date DATE,
    current BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(competition_id, year)
);

CREATE INDEX idx_seasons_competition ON seasons(competition_id);
CREATE INDEX idx_seasons_current ON seasons(current);
```

---

## 4. Fixture Tables

### 4.1 fixtures

```sql
CREATE TABLE fixtures (
    id SERIAL PRIMARY KEY,
    canonical_id UUID DEFAULT gen_random_uuid(),

    -- Identity
    competition_id INTEGER NOT NULL REFERENCES competitions(id),
    season_id INTEGER REFERENCES seasons(id),
    home_team_id INTEGER NOT NULL REFERENCES teams(id),
    away_team_id INTEGER NOT NULL REFERENCES teams(id),

    -- Time
    scheduled_kickoff_utc TIMESTAMP WITH TIME ZONE NOT NULL,
    actual_kickoff_utc TIMESTAMP WITH TIME ZONE,
    timezone VARCHAR(50) DEFAULT 'UTC',

    -- Status
    status VARCHAR(50) DEFAULT 'discovered',
    matchday INTEGER,
    round VARCHAR(100),
    stage VARCHAR(100),

    -- Reconciliation
    source_confidence FLOAT DEFAULT 1.0,
    needs_review BOOLEAN DEFAULT FALSE,
    review_notes TEXT,
    conflict_status VARCHAR(50) DEFAULT 'resolved',

    -- Official source tracking
    official_source_id INTEGER REFERENCES data_sources(id),
    official_fixture_id VARCHAR(200),

    -- Lineup
    lineup_status VARCHAR(50) DEFAULT 'unknown',
    home_lineup_confirmed BOOLEAN DEFAULT FALSE,
    away_lineup_confirmed BOOLEAN DEFAULT FALSE,

    -- Freshness tracking
    last_data_update TIMESTAMP WITH TIME ZONE,
    data_freshness_score INTEGER,

    -- Metadata
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),

    UNIQUE(canonical_id)
);

CREATE INDEX idx_fixtures_kickoff ON fixtures(scheduled_kickoff_utc);
CREATE INDEX idx_fixtures_competition ON fixtures(competition_id);
CREATE INDEX idx_fixtures_teams ON fixtures(home_team_id, away_team_id);
CREATE INDEX idx_fixtures_status ON fixtures(status);
CREATE INDEX idx_fixtures_needs_review ON fixtures(needs_review);
CREATE INDEX idx_fixtures_date_lookup ON fixtures(DATE(scheduled_kickoff_utc));
```

### 4.2 fixture_sources

```sql
CREATE TABLE fixture_sources (
    id SERIAL PRIMARY KEY,
    fixture_id INTEGER NOT NULL REFERENCES fixtures(id) ON DELETE CASCADE,
    source_id INTEGER NOT NULL REFERENCES data_sources(id),
    external_id VARCHAR(200) NOT NULL,
    external_url VARCHAR(500),
    data_payload JSONB,
    payload_checksum VARCHAR(64),

    -- Identified differences
    home_team_id INTEGER REFERENCES teams(id),
    away_team_id INTEGER REFERENCES teams(id),
    kickoff_time TIMESTAMP WITH TIME ZONE,
    competition_id INTEGER REFERENCES competitions(id),

    -- Conflict tracking
    has_conflict BOOLEAN DEFAULT FALSE,
    conflict_type VARCHAR(50),
    conflict_resolved BOOLEAN DEFAULT FALSE,

    -- Freshness
    last_verified TIMESTAMP WITH TIME ZONE,
    last_successful_fetch TIMESTAMP WITH TIME ZONE,
    fetch_count INTEGER DEFAULT 0,
    failure_count INTEGER DEFAULT 0,

    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),

    UNIQUE(source_id, external_id)
);

CREATE INDEX idx_fixture_sources_fixture ON fixture_sources(fixture_id);
CREATE INDEX idx_fixture_sources_source ON fixture_sources(source_id);
CREATE INDEX idx_fixture_sources_conflict ON fixture_sources(has_conflict);
```

### 4.3 match_results

```sql
CREATE TABLE match_results (
    id SERIAL PRIMARY KEY,
    fixture_id INTEGER UNIQUE NOT NULL REFERENCES fixtures(id) ON DELETE CASCADE,

    -- Score
    home_goals INTEGER,
    away_goals INTEGER,
    home_goals_first_half INTEGER,
    away_goals_first_half INTEGER,

    -- xG
    home_xg FLOAT,
    away_xg FLOAT,

    -- Events
    home_penalties INTEGER DEFAULT 0,
    away_penalties INTEGER DEFAULT 0,
    home_red_cards INTEGER DEFAULT 0,
    away_red_cards INTEGER DEFAULT 0,

    -- Source
    source_id INTEGER REFERENCES data_sources(id),
    official_result BOOLEAN DEFAULT FALSE,

    -- Settlement
    result_status VARCHAR(50) DEFAULT 'pending',
    settled_at TIMESTAMP WITH TIME ZONE,

    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_match_results_fixture ON match_results(fixture_id);
```

### 4.4 match_stats

```sql
CREATE TABLE match_stats (
    id SERIAL PRIMARY KEY,
    fixture_id INTEGER UNIQUE NOT NULL REFERENCES fixtures(id) ON DELETE CASCADE,

    -- Shots
    home_shots INTEGER,
    away_shots INTEGER,
    home_shots_on_target INTEGER,
    away_shots_on_target INTEGER,
    home_shots_off_target INTEGER,
    away_shots_off_target INTEGER,
    home_shots_blocked INTEGER,
    away_shots_blocked INTEGER,

    -- Goals
    home_xg FLOAT,
    away_xg FLOAT,

    -- Passing
    home_passes INTEGER,
    away_passes INTEGER,
    home_pass_accuracy FLOAT,
    away_pass_accuracy FLOAT,
    home_throws INTEGER,
    away_throws INTEGER,

    -- Corners
    home_corners INTEGER,
    away_corners INTEGER,

    -- Discipline
    home_yellow_cards INTEGER,
    away_yellow_cards INTEGER,
    home_red_cards INTEGER,
    away_red_cards INTEGER,
    home_fouls INTEGER,
    away_fouls INTEGER,

    -- Possession
    home_possession FLOAT,
    away_possession FLOAT,

    -- Aerial
    home_aerials_won INTEGER,
    away_aerials_won INTEGER,

    -- Other
    home_offsides INTEGER,
    away_offsides INTEGER,
    home_saves INTEGER,
    away_saves INTEGER,
    home_blocks INTEGER,
    away_blocks INTEGER,
    home_clearances INTEGER,
    away_clearances INTEGER,

    -- Source
    source_id INTEGER REFERENCES data_sources(id),
    data_completeness FLOAT DEFAULT 0,

    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_match_stats_fixture ON match_stats(fixture_id);
```

### 4.5 match_events

```sql
CREATE TABLE match_events (
    id SERIAL PRIMARY KEY,
    fixture_id INTEGER NOT NULL REFERENCES fixtures(id) ON DELETE CASCADE,
    event_type VARCHAR(50) NOT NULL,
    minute INTEGER,
    additional_minute INTEGER,
    team VARCHAR(100),
    team_id INTEGER REFERENCES teams(id),
    player VARCHAR(200),
    player_id INTEGER,
    assist_player VARCHAR(200),
    description TEXT,

    -- For goals
    goal_type VARCHAR(50),
    body_part VARCHAR(50),

    -- For cards
    card_type VARCHAR(20),

    -- Position
    x_coord FLOAT,
    y_coord FLOAT,

    source_id INTEGER REFERENCES data_sources(id),
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_match_events_fixture ON match_events(fixture_id);
CREATE INDEX idx_match_events_type ON match_events(event_type);
```

---

## 5. Prediction Tables

### 5.1 predictions

```sql
CREATE TABLE predictions (
    id SERIAL PRIMARY KEY,
    canonical_id UUID DEFAULT gen_random_uuid(),

    -- Identity
    fixture_id INTEGER NOT NULL REFERENCES fixtures(id),
    market VARCHAR(50) NOT NULL,
    selection VARCHAR(200) NOT NULL,
    selection_value FLOAT,

    -- Probability
    raw_probability FLOAT NOT NULL,
    calibrated_probability FLOAT NOT NULL,

    -- Odds
    fair_odds FLOAT NOT NULL,
    closing_odds FLOAT,
    opening_odds FLOAT,

    -- Quality
    confidence VARCHAR(20),
    data_quality VARCHAR(20),
    data_freshness_score INTEGER,

    -- Versioning
    model_version_id INTEGER REFERENCES model_versions(id),
    feature_set_id INTEGER REFERENCES feature_sets(id),

    -- Disagreement tracking
    model_agreement_count INTEGER,
    model_agreement_total INTEGER,
    disagreement_detected BOOLEAN DEFAULT FALSE,

    -- Lineup impact
    lineup_shock_detected BOOLEAN DEFAULT FALSE,
    pre_lineup_probability FLOAT,
    probability_change FLOAT,

    -- Anomaly tracking
    anomaly_detected BOOLEAN DEFAULT FALSE,
    anomaly_type VARCHAR(50),
    anomaly_notes TEXT,

    -- Value
    edge_percentage FLOAT,
    expected_value FLOAT,
    has_value BOOLEAN DEFAULT FALSE,
    min_edge_threshold FLOAT DEFAULT 5.0,

    -- Source
    source_id INTEGER REFERENCES data_sources(id),
    odds_source_id INTEGER REFERENCES data_sources(id),

    -- Lock
    is_locked BOOLEAN DEFAULT FALSE,
    locked_at TIMESTAMP WITH TIME ZONE,

    -- Snapshot
    is_snapshot BOOLEAN DEFAULT FALSE,

    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),

    UNIQUE(canonical_id)
);

CREATE INDEX idx_predictions_fixture ON predictions(fixture_id);
CREATE INDEX idx_predictions_market ON predictions(market);
CREATE INDEX idx_predictions_confidence ON predictions(confidence);
CREATE INDEX idx_predictions_data_quality ON predictions(data_quality);
CREATE INDEX idx_predictions_has_value ON predictions(has_value);
CREATE INDEX idx_predictions_created ON predictions(created_at);
```

### 5.2 prediction_snapshots

```sql
CREATE TABLE prediction_snapshots (
    id SERIAL PRIMARY KEY,
    prediction_id INTEGER NOT NULL REFERENCES predictions(id),
    fixture_id INTEGER NOT NULL REFERENCES fixtures(id),

    -- Timing
    snapshot_type VARCHAR(50) NOT NULL, -- 't-72h', 't-24h', 'lineup', 'final', 'locked'
    minutes_before_kickoff INTEGER,

    -- Values at snapshot time
    probability FLOAT NOT NULL,
    fair_odds FLOAT,
    confidence VARCHAR(20),
    data_quality VARCHAR(20),

    -- Available data at snapshot
    lineup_available BOOLEAN DEFAULT FALSE,
    injuries_available BOOLEAN DEFAULT FALSE,
    odds_available BOOLEAN DEFAULT FALSE,

    -- Model state
    model_version_id INTEGER REFERENCES model_versions(id),
    feature_set_id INTEGER REFERENCES feature_sets(id),

    -- Lineup state
    lineup_shock_detected BOOLEAN DEFAULT FALSE,
    lineup_probability_change FLOAT,

    -- Metadata
    data_freshness_score INTEGER,
    sample_size_used INTEGER,

    created_at TIMESTAMP DEFAULT NOW(),

    UNIQUE(prediction_id, snapshot_type)
);

CREATE INDEX idx_pred_snapshots_prediction ON prediction_snapshots(prediction_id);
CREATE INDEX idx_pred_snapshots_fixture ON prediction_snapshots(fixture_id);
CREATE INDEX idx_pred_snapshots_type ON prediction_snapshots(snapshot_type);
```

### 5.3 prediction_evaluations

```sql
CREATE TABLE prediction_evaluations (
    id SERIAL PRIMARY KEY,
    prediction_id INTEGER NOT NULL REFERENCES predictions(id),
    fixture_id INTEGER NOT NULL REFERENCES fixtures(id),

    -- Result
    actual_outcome VARCHAR(50),
    result VARCHAR(20), -- 'won', 'lost', 'void', 'pending'
    void_reason VARCHAR(200),

    -- Metrics
    brier_score FLOAT,
    log_loss FLOAT,
    calibration_error FLOAT,

    -- CLV
    closing_line_value FLOAT,
    closing_odds_used FLOAT,

    -- Classification
    failure_type VARCHAR(50), -- 'model_error', 'unexpected_event', 'data_error'
    failure_notes TEXT,

    -- Analysis
    expected_vs_actual_xg_home FLOAT,
    expected_vs_actual_xg_away FLOAT,
    key_events TEXT, -- JSON array of key match events

    evaluated_at TIMESTAMP WITH TIME ZONE,

    created_at TIMESTAMP DEFAULT NOW(),

    UNIQUE(prediction_id)
);

CREATE INDEX idx_pred_eval_prediction ON prediction_evaluations(prediction_id);
CREATE INDEX idx_pred_eval_result ON prediction_evaluations(result);
CREATE INDEX idx_pred_eval_failure ON prediction_evaluations(failure_type);
```

### 5.4 prediction_locks

```sql
CREATE TABLE prediction_locks (
    id SERIAL PRIMARY KEY,
    prediction_id INTEGER NOT NULL REFERENCES predictions(id),
    locked_at TIMESTAMP WITH TIME ZONE NOT NULL,
    locked_by VARCHAR(100) DEFAULT 'system',
    lock_type VARCHAR(50) DEFAULT 'kickoff',

    -- State at lock time
    locked_probability FLOAT,
    locked_odds FLOAT,

    -- Confirmation
    confirmed BOOLEAN DEFAULT FALSE,
    confirmed_at TIMESTAMP WITH TIME ZONE,

    created_at TIMESTAMP DEFAULT NOW(),

    UNIQUE(prediction_id, lock_type)
);

CREATE INDEX idx_pred_locks_prediction ON prediction_locks(prediction_id);
```

---

## 6. Model Tables

### 6.1 model_versions

```sql
CREATE TABLE model_versions (
    id SERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    version VARCHAR(50) NOT NULL,
    model_type VARCHAR(50) NOT NULL, -- 'elo', 'poisson', 'xgboost', 'ensemble'
    description TEXT,

    -- Training
    training_start_date DATE,
    training_end_date DATE,
    training_sample_size INTEGER,

    -- Hyperparameters (JSON)
    hyperparameters JSONB,
    training_config JSONB,

    -- Performance
    validation_accuracy FLOAT,
    validation_brier_score FLOAT,
    validation_log_loss FLOAT,
    test_accuracy FLOAT,
    test_brier_score FLOAT,

    -- Status
    status VARCHAR(50) DEFAULT 'experimental', -- 'experimental', 'candidate', 'production', 'retired'
    is_champion BOOLEAN DEFAULT FALSE,
    promoted_at TIMESTAMP WITH TIME ZONE,
    retired_at TIMESTAMP WITH TIME ZONE,

    -- Dependencies
    requires_feature_set_id INTEGER REFERENCES feature_sets(id),
    base_model_id INTEGER REFERENCES model_versions(id),

    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),

    UNIQUE(name, version)
);

CREATE INDEX idx_model_versions_status ON model_versions(status);
CREATE INDEX idx_model_versions_champion ON model_versions(is_champion);
```

### 6.2 feature_sets

```sql
CREATE TABLE feature_sets (
    id SERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    version VARCHAR(50) NOT NULL,
    description TEXT,

    -- Configuration
    features JSONB, -- Array of feature definitions
    lookback_windows JSONB, -- Window sizes per feature
    missing_data_policy VARCHAR(50) DEFAULT 'null',

    -- Stats
    feature_count INTEGER,
    avg_importance FLOAT,

    -- Status
    status VARCHAR(50) DEFAULT 'experimental',

    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),

    UNIQUE(name, version)
);
```

### 6.3 model_performance

```sql
CREATE TABLE model_performance (
    id SERIAL PRIMARY KEY,
    model_version_id INTEGER NOT NULL REFERENCES model_versions(id),

    -- Time window
    period_start DATE NOT NULL,
    period_end DATE NOT NULL,
    sample_size INTEGER,

    -- Metrics
    accuracy FLOAT,
    brier_score FLOAT,
    log_loss FLOAT,
    calibration_error FLOAT,
    roi FLOAT,
    yield_rate FLOAT,

    -- Breakdown
    by_market JSONB, -- Performance by market type
    by_league JSONB, -- Performance by league
    by_odds_range JSONB, -- Performance by odds range
    by_confidence JSONB, -- Performance by confidence level

    -- Bucket performance
    probability_buckets JSONB, -- Accuracy per probability bucket

    calculated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    UNIQUE(model_version_id, period_start)
);
```

---

## 7. Markets Table

### 7.1 markets

```sql
CREATE TABLE markets (
    id SERIAL PRIMARY KEY,
    code VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(200) NOT NULL,
    category VARCHAR(50) NOT NULL, -- '1x2', 'goals', 'corners', 'cards', etc.
    description TEXT,

    -- Model requirements
    model_type VARCHAR(50),
    min_data_quality VARCHAR(20) DEFAULT 'c',
    min_sample_size INTEGER DEFAULT 100,

    -- Reliability
    reliability_score INTEGER,
    accuracy_score INTEGER,
    calibration_score INTEGER,
    backtest_sample_size INTEGER,

    -- Configuration
    enabled BOOLEAN DEFAULT TRUE,
    auto_generate BOOLEAN DEFAULT TRUE,
    priority INTEGER DEFAULT 100,

    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Insert default markets
INSERT INTO markets (code, name, category, model_type, priority) VALUES
('match_winner', 'Match Winner', '1x2', '1x2', 1),
('draw_no_bet', 'Draw No Bet', '1x2', '1x2', 2),
('btts_yes', 'Both Teams To Score - Yes', 'goals', 'btts', 3),
('btts_no', 'Both Teams To Score - No', 'goals', 'btts', 4),
('over_1_5', 'Over 1.5 Goals', 'goals', 'goals', 5),
('over_2_5', 'Over 2.5 Goals', 'goals', 'goals', 6),
('over_3_5', 'Over 3.5 Goals', 'goals', 'goals', 7),
('under_2_5', 'Under 2.5 Goals', 'goals', 'goals', 8),
('corners_over_8_5', 'Corners Over 8.5', 'corners', 'corners', 9),
('corners_over_9_5', 'Corners Over 9.5', 'corners', 'corners', 10),
('corners_over_10_5', 'Corners Over 10.5', 'corners', 'corners', 11),
('cards_over_3_5', 'Cards Over 3.5', 'cards', 'cards', 12),
('cards_over_4_5', 'Cards Over 4.5', 'cards', 'cards', 13),
('home_over_0_5', 'Home Team Over 0.5', 'goals', 'goals', 14),
('away_over_0_5', 'Away Team Over 0.5', 'goals', 'goals', 15);
```

---

## 8. Supporting Tables

### 8.1 players

```sql
CREATE TABLE players (
    id SERIAL PRIMARY KEY,
    canonical_name VARCHAR(200) NOT NULL,
    short_name VARCHAR(100),
    position VARCHAR(50),
    nationality VARCHAR(100),
    birth_date DATE,
    height_cm INTEGER,
    foot VARCHAR(20),

    -- Team
    team_id INTEGER REFERENCES teams(id),
    team_name VARCHAR(200),

    -- Source
    primary_source_id INTEGER REFERENCES data_sources(id),
    external_id VARCHAR(200),

    active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),

    UNIQUE(canonical_name, team_id)
);
```

### 8.2 player_injuries

```sql
CREATE TABLE player_injuries (
    id SERIAL PRIMARY KEY,
    player_id INTEGER NOT NULL REFERENCES players(id),
    team_id INTEGER REFERENCES teams(id),

    injury_type VARCHAR(100),
    severity VARCHAR(50), -- 'minor', 'moderate', 'severe'
    start_date DATE,
    expected_return DATE,
    actual_return DATE,

    status VARCHAR(50) DEFAULT 'injured', -- 'injured', 'doubtful', 'recovered'

    source_id INTEGER REFERENCES data_sources(id),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_injuries_player ON player_injuries(player_id);
CREATE INDEX idx_injuries_team ON player_injuries(team_id);
CREATE INDEX idx_injuries_status ON player_injuries(status);
```

### 8.3 lineups

```sql
CREATE TABLE lineups (
    id SERIAL PRIMARY KEY,
    fixture_id INTEGER NOT NULL REFERENCES fixtures(id),
    team_id INTEGER NOT NULL REFERENCES teams(id),

    formation VARCHAR(20),
    lineup_confirmed BOOLEAN DEFAULT FALSE,
    confirmed_at TIMESTAMP WITH TIME ZONE,

    source_id INTEGER REFERENCES data_sources(id),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),

    UNIQUE(fixture_id, team_id)
);

CREATE INDEX idx_lineups_fixture ON lineups(fixture_id);
```

### 8.4 lineup_players

```sql
CREATE TABLE lineup_players (
    id SERIAL PRIMARY KEY,
    lineup_id INTEGER NOT NULL REFERENCES lineups(id),
    player_id INTEGER REFERENCES players(id),
    player_name VARCHAR(200),
    position VARCHAR(20),

    is_starting BOOLEAN DEFAULT TRUE,
    shirt_number INTEGER,

    -- For starting XI
    position_x INTEGER, -- 1-11 for formation visualization
    position_y INTEGER,

    -- Status
    is_confirmed BOOLEAN DEFAULT FALSE,
    is_substitute BOOLEAN DEFAULT FALSE,

    -- Impact (to be calculated)
    importance_score FLOAT, -- 0-100, impact on prediction if missing

    created_at TIMESTAMP DEFAULT NOW(),

    UNIQUE(lineup_id, player_id)
);
```

### 8.5 odds_records

```sql
CREATE TABLE odds_records (
    id SERIAL PRIMARY KEY,
    fixture_id INTEGER NOT NULL REFERENCES fixtures(id),
    market VARCHAR(50) NOT NULL,
    selection VARCHAR(200) NOT NULL,

    bookmaker VARCHAR(100),
    bookmaker_id INTEGER REFERENCES data_sources(id),

    decimal_odds FLOAT,
    american_odds INTEGER,
    fractional_odds VARCHAR(20),

    -- Timing
    odds_type VARCHAR(50) DEFAULT 'current', -- 'opening', 'current', 'closing'
    recorded_at TIMESTAMP WITH TIME ZONE NOT NULL,

    -- Movement
    opening_odds FLOAT,
    closing_odds FLOAT,
    movement_percentage FLOAT,

    source_id INTEGER REFERENCES data_sources(id),

    created_at TIMESTAMP DEFAULT NOW(),

    UNIQUE(fixture_id, market, selection, bookmaker, odds_type)
);

CREATE INDEX idx_odds_fixture ON odds_records(fixture_id);
CREATE INDEX idx_odds_market ON odds_records(market);
CREATE INDEX idx_odds_recorded ON odds_records(recorded_at);
```

### 8.6 raw_data_archive

```sql
CREATE TABLE raw_data_archive (
    id SERIAL PRIMARY KEY,
    source_id INTEGER NOT NULL REFERENCES data_sources(id),
    endpoint VARCHAR(200) NOT NULL,
    external_id VARCHAR(200),

    payload JSONB NOT NULL,
    payload_checksum VARCHAR(64) NOT NULL,

    status VARCHAR(50) DEFAULT 'archived', -- 'archived', 'processed', 'failed'
    error_message TEXT,

    retrieved_at TIMESTAMP WITH TIME ZONE NOT NULL,
    processed_at TIMESTAMP WITH TIME ZONE,

    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_raw_archive_source ON raw_data_archive(source_id);
CREATE INDEX idx_raw_archive_checksum ON raw_data_archive(payload_checksum);
CREATE INDEX idx_raw_archive_retrieved ON raw_data_archive(retrieved_at);
```

### 8.7 data_freshness

```sql
CREATE TABLE data_freshness (
    id SERIAL PRIMARY KEY,
    fixture_id INTEGER NOT NULL REFERENCES fixtures(id),

    -- Individual data types with timestamps
    fixtures_updated_at TIMESTAMP WITH TIME ZONE,
    results_updated_at TIMESTAMP WITH TIME ZONE,
    stats_updated_at TIMESTAMP WITH TIME ZONE,
    odds_updated_at TIMESTAMP WITH TIME ZONE,
    injuries_updated_at TIMESTAMP WITH TIME ZONE,
    lineups_updated_at TIMESTAMP WITH TIME ZONE,

    -- Calculated scores
    overall_freshness_score INTEGER,
    oldest_data_type VARCHAR(50),
    oldest_data_age_minutes INTEGER,

    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    UNIQUE(fixture_id)
);
```

### 8.8 intelligence_events

```sql
CREATE TABLE intelligence_events (
    id SERIAL PRIMARY KEY,
    fixture_id INTEGER REFERENCES fixtures(id),
    team_id INTEGER REFERENCES teams(id),
    competition_id INTEGER REFERENCES competitions(id),

    event_type VARCHAR(100) NOT NULL,
    event_category VARCHAR(50), -- 'manager', 'injury', 'transfer', 'rotation', etc.

    description TEXT,
    impact_score INTEGER, -- -100 to +100
    affected_markets JSONB, -- Which markets this affects

    source_id INTEGER REFERENCES data_sources(id),
    confidence VARCHAR(20), -- 'confirmed', 'rumored', 'potential'

    detected_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_intel_fixture ON intelligence_events(fixture_id);
CREATE INDEX idx_intel_type ON intelligence_events(event_type);
CREATE INDEX idx_intel_impact ON intelligence_events(impact_score);
```

---

## 9. Document History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-08-29 | System | Initial schema |

---

## 10. Related Documents

- [01-MASTER-ARCHITECTURE.md](01-MASTER-ARCHITECTURE.md)
- [09-Fixture-Reconciliation.md](09-Fixture-Reconciliation.md)
- [10-Data-Quality-Spec.md](10-Data-Quality-Spec.md)
- [11-Model-Governance.md](11-Model-Governance.md)
