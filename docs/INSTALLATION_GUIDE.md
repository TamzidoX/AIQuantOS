# Installation Guide

## Option A: Docker Compose (Recommended)

```bash
git clone <repo-url> ai-trading-platform
cd ai-trading-platform
cp .env.example .env
docker compose up --build
```

Access:
- Frontend: http://localhost:5173
- API: http://localhost:8000/docs
- Nginx proxy: http://localhost

## Option B: Local Development

### Backend

```bash
pip install -e ".[dev]"
# Start PostgreSQL and Redis locally
uvicorn trading_platform.main:app --reload --app-dir backend/src
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

## Post-Install Configuration

After bootstrap, configure the platform entirely through the browser admin panel.
Only initial database URL, Redis URL, and JWT secret require `.env` bootstrap values.

## Default Trading Mode

All installations default to **Paper Trading**. Live trading requires explicit admin configuration.
