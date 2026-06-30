# Banco de Dados

> Fonte completa: [`../context/commands.md`](../context/commands.md#database). Regras de migration: [`../agents/database-agent.md`](../agents/database-agent.md).

```bash
# De api/, venv ativo
make db-migrate          # alembic upgrade head
make db-migrate-down     # alembic downgrade -1 (rollback último)
make db-reset            # ⚠️ DROP + recreate — DEV ONLY, sempre confirmar antes
make db-seed-permissions # Seed RBAC (idempotente)
make db-shell            # PostgreSQL shell via Docker
make db-backup           # Backup → backups/ironlog_YYYYMMDD_HHMMSS.sql
```

**Regra inviolável:** nunca editar migrations existentes em `api/alembic/versions/` — apenas criar novas. `make db-reset` exige confirmação explícita do usuário (ver [`../permissions.md`](../permissions.md)).
