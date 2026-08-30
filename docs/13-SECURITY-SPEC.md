# 13 - Security Specification

## Document Info
- **Version**: 1.0
- **Date**: 2026-08-29
- **Status**: APPROVED

---

## 1. Security Principles

1. **No secrets in code** - All API keys in environment variables
2. **Database isolation** - Credentials never exposed to frontend
3. **Input validation** - All API inputs validated with Pydantic
4. **SQL injection protection** - SQLAlchemy ORM prevents injection
5. **Rate limiting** - Per-source, per-endpoint limits
6. **CORS configuration** - Frontend only, localhost only
7. **Audit logging** - All significant actions logged

---

## 2. API Key Management

### 2.1 Environment Variables

```bash
# Database
DATABASE_URL=postgresql+asyncpg://postgres:${DB_PASSWORD}@localhost:5432/football_intelligence
DB_PASSWORD=<strong-random-password>

# Redis
REDIS_PASSWORD=<strong-random-password>

# External APIs
FOOTBALL_DATA_API_KEY=<key>
ODDS_API_KEY=<key>
OPENCODE_API_KEY=<key>

# Frontend (public keys only)
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### 2.2 Never Expose
- Database credentials
- Redis credentials
- API keys for external services
- Internal service URLs

---

## 3. API Security

### 3.1 Rate Limiting

```python
RATE_LIMITS = {
    "fixtures": {"requests": 60, "period": 60},  # per minute
    "predictions": {"requests": 30, "period": 60},
    "admin": {"requests": 10, "period": 60}
}
```

### 3.2 Input Validation

```python
class FixtureQuery(BaseModel):
    date: Optional[date] = None
    competition_id: Optional[int] = Field(None, ge=1)
    limit: int = Field(100, ge=1, le=500)
    offset: int = Field(0, ge=0)
```

---

## 4. CORS Configuration

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)
```

---

## 5. Document History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-08-29 | System | Initial specification |
