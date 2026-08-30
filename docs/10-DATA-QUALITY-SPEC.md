# 10 - Data Quality Specification

## Document Info
- **Version**: 1.0
- **Date**: 2026-08-29
- **Status**: APPROVED

---

## 1. Quality Dimensions

| Dimension | Description | Weight |
|-----------|-------------|--------|
| Completeness | Percentage of expected data present | 0.25 |
| Freshness | How recently data was updated | 0.25 |
| Accuracy | Consistency across sources | 0.25 |
| Consistency | Internal data consistency | 0.25 |

---

## 2. Quality Scoring

### 2.1 Overall Score

```python
def calculate_quality_score(
    completeness: float,
    freshness: float,
    accuracy: float,
    consistency: float
) -> tuple:
    """
    Calculate overall quality score and grade.
    """
    weights = {
        "completeness": 0.25,
        "freshness": 0.25,
        "accuracy": 0.25,
        "consistency": 0.25
    }

    overall = (
        completeness * weights["completeness"] +
        freshness * weights["freshness"] +
        accuracy * weights["accuracy"] +
        consistency * weights["consistency"]
    )

    grade = score_to_grade(overall)

    return {
        "overall": round(overall * 100, 1),
        "grade": grade,
        "breakdown": {
            "completeness": round(completeness * 100, 1),
            "freshness": round(freshness * 100, 1),
            "accuracy": round(accuracy * 100, 1),
            "consistency": round(consistency * 100, 1)
        }
    }


def score_to_grade(score: float) -> str:
    if score >= 0.95:
        return "A+"
    elif score >= 0.90:
        return "A"
    elif score >= 0.80:
        return "B"
    elif score >= 0.70:
        return "C"
    elif score >= 0.50:
        return "D"
    else:
        return "INSUFFICIENT"
```

---

## 3. Data Freshness Tracking

### 3.1 Freshness Calculation

```python
def calculate_freshness_score(
    last_updated: datetime,
    data_type: str,
    fixture_kickoff: datetime = None
) -> dict:
    """
    Calculate freshness score for a data point.
    """
    now = datetime.utcnow()

    if fixture_kickoff:
        minutes_to_kickoff = (fixture_kickoff - now).total_seconds() / 60
    else:
        minutes_to_kickoff = None

    # Age of data in minutes
    age_minutes = (now - last_updated).total_seconds() / 60

    # Maximum acceptable age by type
    max_ages = {
        "odds": 30,
        "lineups": 120,
        "injuries": 2880,
        "fixtures": 2880,
        "results": 240,
        "stats": 240
    }

    max_age = max_ages.get(data_type, 60)

    # Calculate score
    if age_minutes <= max_age * 0.25:
        freshness = 1.0
        level = "excellent"
    elif age_minutes <= max_age * 0.5:
        freshness = 0.9
        level = "good"
    elif age_minutes <= max_age:
        freshness = 0.7
        level = "acceptable"
    elif age_minutes <= max_age * 2:
        freshness = 0.4
        level = "stale"
    else:
        freshness = 0.1
        level = "expired"

    # Adjust for proximity to kickoff
    if minutes_to_kickoff and minutes_to_kickoff < age_minutes:
        freshness *= 0.5  # Data older than time to kickoff

    return {
        "freshness_score": round(freshness * 100, 1),
        "level": level,
        "age_minutes": round(age_minutes, 1),
        "max_age_minutes": max_age,
        "last_updated": last_updated.isoformat()
    }
```

---

## 4. Fixture Data Quality

### 4.1 Fixture Quality Assessment

```python
def assess_fixture_quality(
    fixture_id: int,
    data: dict
) -> dict:
    """
    Assess overall quality for a fixture.
    """
    scores = {}

    # Completeness
    required_fields = [
        "home_team", "away_team", "competition",
        "kickoff", "season", "venue"
    ]
    present = sum(1 for f in required_fields if data.get(f))
    scores["completeness"] = present / len(required_fields)

    # Source count
    source_count = len(data.get("sources", []))
    scores["source_count_score"] = min(1.0, source_count / 3)

    # Source agreement
    if source_count >= 2:
        scores["accuracy"] = calculate_source_agreement(data["sources"])
    else:
        scores["accuracy"] = 0.5

    # Freshness
    last_update = data.get("last_data_update", datetime.min)
    scores["freshness"] = calculate_freshness_score(
        last_update,
        "fixtures"
    )["freshness_score"] / 100

    # Calculate overall
    overall = (
        scores["completeness"] * 0.30 +
        scores["source_count_score"] * 0.20 +
        scores["accuracy"] * 0.25 +
        scores["freshness"] * 0.25
    )

    return {
        "fixture_id": fixture_id,
        "overall_score": round(overall * 100, 1),
        "grade": score_to_grade(overall),
        "components": {
            "completeness": round(scores["completeness"] * 100, 1),
            "source_count": source_count,
            "accuracy": round(scores["accuracy"] * 100, 1),
            "freshness": round(scores["freshness"] * 100, 1)
        },
        "recommendation": get_quality_recommendation(overall)
    }


def get_quality_recommendation(score: float) -> str:
    if score >= 0.90:
        return "HIGH QUALITY - Full prediction confidence"
    elif score >= 0.75:
        return "GOOD - Standard prediction confidence"
    elif score >= 0.60:
        return "MODERATE - Reduced confidence, flag predictions"
    elif score >= 0.40:
        return "POOR - Low confidence, limit selections"
    else:
        return "INSUFFICIENT - Do not generate predictions"
```

---

## 5. Document History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-08-29 | System | Initial specification |

---

## 6. Related Documents

- [01-MASTER-ARCHITECTURE.md](01-MASTER-ARCHITECTURE.md)
- [08-BACKTESTING-SPEC.md](08-BACKTESTING-SPEC.md)
- [11-MODEL-GOVERNANCE.md](11-MODEL-GOVERNANCE.md)
