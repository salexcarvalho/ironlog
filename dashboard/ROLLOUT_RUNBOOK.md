# Dashboard Rollout Runbook

## 1. Pre-deploy Checklist

- API em execução e saudável (`/api/v1/health`).
- Migrations aplicadas (`alembic upgrade head`).
- Permissões seedadas para roles (`owner`, `manager`, `professional`, `staff`).
- Variáveis de cookie/auth configuradas no backend.

## 2. Build and Deploy

```bash
# From repository root
cd api
docker compose up -d --build api dashboard postgres redis
```

Expected endpoints:

- API docs: `http://localhost:9500/api/v1/docs`
- Dashboard: `http://localhost:3000`

## 3. Smoke Validation

1. Abrir dashboard em `/login`.
2. Login com usuário válido.
3. Selecionar academia no tenant switcher.
4. Validar carregamento de:
   - Overview
   - Members
   - Ranking
   - LGPD (Privacy)
5. Logout e verificar retorno para `/login`.

## 4. Rollback

```bash
cd api
docker compose down
docker compose up -d --build api postgres redis
```

Use rollback de banco somente se houver migration incompatível:

```bash
cd api
source venv/bin/activate
alembic downgrade -1
```
