# Deploy — IronLog

> ⚠️ Pipeline CI/CD ainda não configurado (TBD). Este documento descreve o processo manual atual.

## Ambientes

| Ambiente | Descrição | Branch |
|----------|-----------|--------|
| Desenvolvimento | Local, hot-reload | qualquer |
| Staging | Validação pré-release | develop |
| Produção | Usuários reais | main |

## Pré-requisitos de Deploy

Antes de qualquer deploy, executar o quality gate:
- `make test` (API)
- `npm run test:e2e` (Dashboard)
- `npm run build` (Dashboard — verificar sem erros)
- Verificar `docker-compose.production.yml`

Ver checklist completo em `prompts/release.md`.

## Deploy — API

```bash
cd api

# Build da imagem
docker build -t ironlog-api:TAG .

# Aplicar migrations (SEMPRE antes do deploy)
# Ter backup do banco antes de migrar em produção
make db-backup
make db-migrate

# Subir novo container
docker-compose -f docker-compose.production.yml up -d api
```

## Deploy — Dashboard

```bash
cd dashboard

# Build de produção
npm run build

# Verificar output em dist/
ls dist/

# Deploy dos arquivos estáticos via Nginx
# (configuração em dashboard/nginx.conf e ROLLOUT_RUNBOOK.md)
```

Ver `dashboard/ROLLOUT_RUNBOOK.md` para passos detalhados.

## Rollback

### API

```bash
# Reverter para imagem anterior
docker-compose -f docker-compose.production.yml up -d api --no-deps ironlog-api:VERSION-ANTERIOR

# Se migration revertida for necessária
make db-migrate-down
```

### Dashboard

```bash
# Restaurar arquivos estáticos da versão anterior
# ou reverter para commit anterior e fazer rebuild
```

## Validação Pós-Deploy

```bash
# Health check da API
curl https://api.ironlog.app/api/v1/health

# Verificar logs
docker-compose logs --tail=50 api
```

## Variáveis de Ambiente de Produção

As seguintes variáveis são **obrigatórias** e nunca devem usar valores de desenvolvimento:

- `SECRET_KEY` — chave segura gerada (não placeholder)
- `JWT_SECRET_KEY` — chave segura gerada (não placeholder)  
- `DATABASE_URL` — banco de produção
- `REDIS_URL` — Redis de produção
- `DEBUG=false`
- `CORS_ORIGINS` — apenas origens autorizadas

## Notas

- Migrations em produção sempre em janela de manutenção
- Ter plano de rollback testado antes de ir para produção
- Monitorar logs por 30 minutos após deploy
