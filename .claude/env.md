# Variáveis de Ambiente — IronLog

> Estrutura apenas. **Nenhum valor real é listado aqui.** `.env` não pode ser lido pelo Claude (bloqueado em [settings.json](settings.json) `deny`). Fonte: `.env.example` na raiz e por sub-projeto (não lidos diretamente — esta seção é TODO até ser auditada manualmente).

## Por sub-projeto

| Sub-projeto | Arquivo de exemplo |
|---|---|
| Raiz / Docker Compose | `.env.example` |
| API | `api/.env.example` (referenciado em `context/risks.md` RISK-002) |
| Dashboard | TODO: confirmar se existe `dashboard/.env.example` |

## Categorias conhecidas (via `context/` e `agents/`)

- **Auth/JWT**: `SECRET_KEY` (RISK-002 — nunca usar o placeholder `change-me-to-random-string-in-production` em produção)
- **Banco**: conexão PostgreSQL (asyncpg)
- **Cache/Queue**: conexão Redis, Celery broker
- **CORS**: `CORS_ORIGINS` — nunca `*` em produção (RISK-005)
- **Storage**: MinIO (object storage para avatares, logos) — ver `ARCHITECTURE.md` seção 17.3

## Regras

1. Nunca copiar valores reais de `.env` para documentação, código ou logs.
2. Ao adicionar uma variável nova, documentar a *estrutura* (nome + propósito) aqui, nunca o valor.
3. Gerar `SECRET_KEY` forte (mínimo 32 chars aleatórios) antes de qualquer deploy real — ver [agents/security-agent.md](agents/security-agent.md).

## TODO

- TODO: auditar `.env.example` de cada sub-projeto e listar nomes de variáveis (sem valores) aqui. **Bloqueado para o Claude:** `Read(**/.env.*)` está em `deny` em [settings.json](settings.json) — inclui `.env.example`. Auditoria precisa ser feita manualmente fora desta ferramenta, ex: `grep '^[A-Z_].*=' .env.example` no terminal, e o resultado (só nomes de variável, nunca valores) colado aqui.
- TODO: confirmar se há `.env` específico para testes (`api/.env.test`?).

Variáveis confirmadas indiretamente (via `api/scripts/staging_gate.py`, documentado em [`../../api/scripts/README.md`](../../api/scripts/README.md), não lendo `.env` diretamente): `STAGING_API_BASE_URL`, `STAGING_EMAIL`, `STAGING_PASSWORD`, `STAGING_GYM_ID` (opcional), `STAGING_CSRF_HEADER` (opcional), `STAGING_CSRF_COOKIE` (opcional). Variáveis de MinIO confirmadas via `docker-compose.yml`/`api/docker-compose.production.yml` (arquivos de infra, não `.env`, portanto legíveis): `MINIO_ROOT_USER`, `MINIO_ROOT_PASSWORD`, `MINIO_ENDPOINT`, `MINIO_ACCESS_KEY`, `MINIO_SECRET_KEY`, `MINIO_BUCKET`, `MINIO_SECURE`.
