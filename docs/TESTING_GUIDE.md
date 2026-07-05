# Testing Guide

## Test Layout

| Type | Path | Purpose |
|------|------|---------|
| Unit | `backend/tests/unit/` | Domain, config, handlers, risk |
| Integration | `backend/tests/integration/` | DB, Redis, API with TestClient |
| E2E | Phase 5 | Playwright full stack |

## Running Tests

```bash
pytest backend/tests -v
pytest backend/tests --cov=trading_platform --cov-report=term-missing
```

## Mock Adapters

- **MT5:** `MockMT5Adapter` in `infrastructure/mt5/` — use in all CI tests
- **Gemini:** mock `GeminiClient` with deterministic responses in unit tests

## Coverage Policy

- Minimum **90%** line coverage for modules marked complete
- CI fails below threshold for touched packages
- No `# pragma: no cover` without architect approval

## CI Pipeline

GitHub Actions runs: Black, Ruff, MyPy, PyTest with coverage on every push/PR.

## Writing Tests

- Use `pytest-asyncio` for async handlers
- Clear `get_settings.cache_clear()` between config tests
- Use `Settings.model_construct()` to test domain logic without .env interference
- Integration tests require Docker Compose services or pytest fixtures with test DB
