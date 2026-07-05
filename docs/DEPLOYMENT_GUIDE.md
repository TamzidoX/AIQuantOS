# Deployment Guide

## Production Stack

```
Internet -> Nginx (TLS) -> Frontend (static)
                         -> Backend (FastAPI)
                         -> PostgreSQL
                         -> Redis
```

## Steps

1. Provision server with Docker and Docker Compose
2. Copy `.env.production` from `.env.example` and set strong secrets
3. Set `APP_ENV=production`, `APP_DEBUG=false`
4. Keep `LIVE_TRADING_ENABLED=false` until staged validation complete
5. Run `docker compose -f docker-compose.yml up -d --build`
6. Run Alembic migrations: `docker compose exec backend alembic upgrade head`
7. Configure TLS certificates in Nginx
8. Verify health: `GET /api/v1/health`

## Backup

- PostgreSQL: daily `pg_dump` to encrypted storage (see MAINTENANCE_GUIDE.md)
- Redis: RDB snapshots if session persistence required

## Rollback

1. Stop containers
2. Restore PostgreSQL from last backup
3. Deploy previous Docker image tag
4. Verify health and audit logs

## Monitoring

- Prometheus metrics endpoint (Phase 3)
- Structured JSON logs to stdout for log aggregation
- Alert on health check failures and daily loss limit breaches
