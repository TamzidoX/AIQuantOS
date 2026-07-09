# AIQuantOS - The Ultimate Full Automated AI Trading Platform

Production-grade browser-based AI-assisted quantitative trading platform for **research, strategy development, backtesting, and paper trading** (live trading disabled by default).

**Developer:** Tamzid Hossain Patowary  
**Copyright:** © AIQuantOS by Tamzid Hossain Patowary

## Enterprise Engineering Team

This project follows a full software-company workflow: architecture first, assumption log, phased delivery, and quality gates (Black, Ruff, MyPy, PyTest, coverage, security scan) on every module.

## Phase Status

| Phase | Status | Focus |
|-------|--------|-------|
| 1 | **Complete** | Architecture, scaffolding, health API, tests |
| 2 | Next | Auth, persistence, dockable desktop shell |
| 3 | Planned | MT5 sync, market data, monitoring |
| 4 | Planned | Strategies, MTF, backtest, AI, journal |
| 5 | Planned | Analytics, notifications, production |

## Tech Stack

Python 3.12 · FastAPI · React · TypeScript · TailwindCSS · PostgreSQL · Redis · SQLAlchemy · Alembic · Docker · Nginx · MT5 · Gemini · Plotly · Lightweight Charts · pandas-ta · PyTest · MyPy · Ruff · Black

## Safety Defaults

- **Paper trading is the default mode**
- **Live trading disabled** unless explicitly enabled by admin with dual confirmation
- AI never bypasses risk management or guarantees profitability

## Quick Start

```bash
cp .env.example .env
pip install -e ".[dev]"
uvicorn trading_platform.main:app --reload --app-dir backend/src
cd frontend && npm install && npm run dev
```

For a local beta/demo run:

```bash
python scripts/run_demo.py
```

Or: `docker compose up --build`

For a public beta demo on a server with a real IP:

1. Copy `.env.example` to `.env.production`.
2. Set `APP_ENV=production`, `APP_DEBUG=false`, `APP_HOST=0.0.0.0`, and `CORS_ORIGINS=*`.
3. Use `docker compose up -d --build` on the target server.
4. Open `http://<server-ip>/` in any browser.

## Documentation

| Guide | Description |
|-------|-------------|
| [Architecture](docs/ARCHITECTURE.md) | System design and module interactions |
| [Assumption Log](docs/ASSUMPTION_LOG.md) | Design decisions and defaults |
| [Roadmap](docs/ROADMAP.md) | Phased implementation plan |
| [Database Schema](docs/DATABASE_SCHEMA.md) | PostgreSQL design |
| [API Design](docs/API_DESIGN.md) | REST and WebSocket contracts |
| [Developer Guide](docs/DEVELOPER_GUIDE.md) | Dev setup and standards |
| [Installation Guide](docs/INSTALLATION_GUIDE.md) | Install locally or via Docker |
| [Deployment Guide](docs/DEPLOYMENT_GUIDE.md) | Production deployment |
| [Maintenance Guide](docs/MAINTENANCE_GUIDE.md) | Backup, rollback, upgrades |
| [Configuration Guide](docs/CONFIGURATION_GUIDE.md) | Browser-based settings |
| [User Manual](docs/USER_MANUAL.md) | End-user overview |
| [Strategy Development](docs/STRATEGY_DEVELOPMENT_GUIDE.md) | Plugin strategies and MTF |
| [Testing Guide](docs/TESTING_GUIDE.md) | QA standards and coverage |
| [Security Guide](docs/SECURITY_GUIDE.md) | Auth, RBAC, live trading safeguards |
"# AIQuantOS" 
"# AIQuantOS" 
