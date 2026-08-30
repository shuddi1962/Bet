# 14 - Testing Specification

## Document Info
- **Version**: 1.0
- **Date**: 2026-08-29
- **Status**: APPROVED

---

## 1. Testing Layers

| Layer | Scope | Tools |
|-------|-------|-------|
| Unit | Individual functions/classes | pytest |
| Integration | API endpoints, DB | pytest, httpx |
| Model | Predictions, calibration | Custom assertions |
| E2E | Full pipeline | pytest + fixtures |

---

## 2. Critical Test Categories

### 2.1 Probability Validation
```python
def test_probability_bounds():
    """Probabilities must be between 0 and 1"""
    for p in calculate_probabilities(fixture):
        assert 0 <= p <= 1

def test_1x2_sums():
    """1X2 must approximately sum to 1"""
    h, d, a = get_1x2(fixture)
    assert abs(h + d + a - 1.0) < 0.02

def test_fair_odds_positive():
    """Fair odds must be greater than 1"""
    assert fair_odds(0.5) > 1.0
```

### 2.2 Model Tests
```python
def test_no_leakage():
    """Model only uses pre-match data"""
    # Verify features don't contain future data
    features = generate_features(fixture, cutoff_time=fixture.kickoff)
    assert not contains_future_data(features)

def test_calibration():
    """Probabilities well-calibrated"""
    brier = calculate_brier_score(predictions, outcomes)
    assert brier < 0.25
```

### 2.3 API Tests
```python
async def test_fixtures_by_date():
    response = await client.get("/api/fixtures?date=2026-08-29")
    assert response.status_code == 200
    assert len(response.json()["data"]) > 0

async def test_prediction_immutable():
    """Predictions cannot be modified"""
    pred = await create_prediction(...)
    with pytest.raises(Exception):
        await modify_prediction(pred.id, new_prob=0.8)
```

---

## 3. Document History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-08-29 | System | Initial specification |
