# Maintenance Guide

## Routine Tasks

| Task | Frequency | Action |
|------|-----------|--------|
| DB backup | Daily | `pg_dump` scripted in `scripts/backup_db.sh` |
| Log rotation | Daily | 30-day hot retention; compress archives |
| Dependency updates | Monthly | Review Dependabot PRs; run full test suite |
| Security scan | Weekly | bandit + pip audit in CI |

## Upgrades

1. Backup database
2. Pull latest release tag
3. Run migrations: `alembic upgrade head`
4. Rebuild containers: `docker compose up -d --build`
5. Run smoke tests against `/api/v1/health`
6. Monitor audit logs for 24 hours

## Rollback Procedure

1. `docker compose down`
2. Restore DB from backup
3. Checkout previous release tag
4. `docker compose up -d --build`
5. Document incident in audit log

## Troubleshooting

| Symptom | Check |
|---------|-------|
| API unhealthy | PostgreSQL/Redis connectivity, `.env` DATABASE_URL |
| WS disconnects | Nginx proxy_upgrade headers, token expiry |
| MT5 sync stale | MT5 terminal running, credentials in broker_connections |
| High latency | Redis cache hit rate, DB query plans |

See logs: `docker compose logs -f backend`
