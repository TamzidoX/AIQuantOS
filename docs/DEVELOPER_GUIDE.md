# Developer Guide

## Prerequisites

- Python 3.12+
- Node.js 20+
- PostgreSQL 16 and Redis 7 (or Docker Compose)
- Git

## Setup

```bash
cp .env.example .env
pip install -e ".[dev]"
cd frontend && npm install
```

Run backend: `uvicorn trading_platform.main:app --reload --app-dir backend/src`

Run frontend: `cd frontend && npm run dev`

## Project Structure

```
backend/src/trading_platform/
  core/           # Config, DI, logging
  domain/         # Entities, events, repository ports
  application/    # CQRS handlers
  infrastructure/ # DB, Redis, MT5, Gemini adapters
  presentation/   # FastAPI routes, WebSocket
  data/ ... security/  # Domain modules
backend/tests/unit|integration/
frontend/src/     # React + TypeScript + Tailwind
docs/               # Architecture and guides
```

## Coding Standards

- Clean Architecture: dependencies point inward
- Type hints on all public functions
- Google-style docstrings
- Structured logging via `get_logger()`
- Pydantic validation at API boundaries
- Repository pattern for persistence
- Domain events for cross-module communication

## Quality Gates (required before PR)

```bash
black backend/src backend/tests
ruff check backend/src backend/tests
mypy backend/src
pytest backend/tests -v --cov=trading_platform
```

Coverage target: **>= 90%** for completed modules.

## Adding a Module

1. Define domain entities and repository interface in `domain/`
2. Add command/query handlers in `application/`
3. Implement adapter in `infrastructure/`
4. Expose routes in `presentation/`
5. Register services in DI container lifespan
6. Write unit and integration tests
7. Update API_DESIGN.md and ARCHITECTURE.md
