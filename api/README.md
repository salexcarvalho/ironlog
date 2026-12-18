# 🔌 IronLog API

> Backend escalável para o app IronLog — registro de treinos de musculação.
>
> Python + FastAPI + PostgreSQL + Redis + Docker

[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi)](https://fastapi.tiangolo.com)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql)](https://postgresql.org)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker)](https://docker.com)

---

## 🚀 Quick Start

### Pré-requisitos

- **Docker Desktop** rodando no Windows com integração WSL2 ativa
- **Python 3.12+** e `venv` no WSL2

> **WSL2 — fix do socket Docker após restart:**
> Após reiniciar o Docker Desktop, o socket pode não estar disponível. Execute:
> ```bash
> sudo chmod 666 /mnt/wsl/docker-desktop/shared-sockets/host-services/docker.proxy.sock
> sudo ln -sf /mnt/wsl/docker-desktop/shared-sockets/host-services/docker.proxy.sock /var/run/docker.sock
> ```

---

### Opção 1 — Docker completo (recomendado)

```bash
cd api

# 1. Subir toda a stack (API + PostgreSQL + Redis + MinIO)
make infra
# ou: docker compose up -d

# 2. Verificar status
make ps

# 3. Testar
curl http://localhost:9500/api/v1/health

# 4. Swagger UI
make swagger
# → http://localhost:9500/api/v1/docs

# 5. Parar
make down-infra
```

> **Atenção:** Após mudar o código, é necessário rebuild:
> ```bash
> docker compose build api && docker compose up -d api
> ```

---

### Opção 2 — API local + infra Docker (desenvolvimento)

```bash
cd api

# 1. Criar e ativar venv
python3 -m venv venv
source venv/bin/activate

# 2. Instalar dependências
pip install -e .

# 3. Subir apenas PostgreSQL + Redis + MinIO
make infra

# 4. Configurar variáveis de ambiente
export DATABASE_URL="postgresql+asyncpg://postgres:postgres@localhost:5432/ironlog"
export REDIS_URL="redis://localhost:6379/0"

# 5. Rodar migrations
make db-migrate

# 6. Iniciar API com hot-reload
make dev
# → http://localhost:9500/api/v1/docs
```

---

### Comandos úteis

```bash
make ps              # Status dos containers
make infra-logs      # Logs em tempo real
make down-infra      # Para e remove containers
make db-migrate      # Roda Alembic migrations
make db-migrate-down # Rollback da última migration
make db-reset        # Reset completo do banco
make db-shell        # Abre psql interativo
make db-backup       # Dump do banco em backups/
make test            # Roda pytest
make test-cov        # pytest com coverage
make lint            # ruff check
make format          # ruff format
make swagger         # Abre Swagger UI no browser
make help            # Lista todos os comandos
```

---

### Verificação rápida

```bash
# Health check
curl http://localhost:9500/api/v1/health

# Resposta esperada:
# {"success":true,"data":{"status":"ok","database":"connected",...}}
```

---

## 📚 Documentação

| Recurso | URL |
|---------|-----|
| Swagger UI | `/api/v1/docs` |
| Redoc | `/api/v1/redoc` |
| OpenAPI JSON | `/api/v1/openapi.json` |
| Health Check | `/api/v1/health` |
| Metrics Snapshot | `/api/v1/health/metrics` |

### Admin Dashboard

| Endpoint | Método | Descrição |
|----------|--------|-----------|
| `/api/v1/admin/users` | GET | Listar usuários |
| `/api/v1/admin/users/{id}` | GET/DELETE | Ver/Deletar usuário |
| `/api/v1/admin/exercises` | GET/POST | Gerenciar exercícios |
| `/api/v1/admin/exercises/{id}` | DELETE | Deletar exercício |
| `/api/v1/admin/muscle-groups` | GET | Listar grupos musculares |
| `/api/v1/admin/metrics` | GET | Métricas do sistema |

**Auth Admin:** `Authorization: Bearer <ADMIN_SECRET>`

> Configure `ADMIN_SECRET` no `.env` (sem hardcode em código).

---

## 🏗️ Endpoints

### Auth (`/api/v1/auth`)

Autenticação suportada:
- **Mobile/API clients:** `Authorization: Bearer <access_token>`
- **Dashboard web:** cookies httpOnly (`access`/`refresh`) com `withCredentials`
- **Proteção CSRF (dashboard):** enviar header `X-CSRF-Token` com o valor do cookie `ironlog_csrf_token` em `POST/PUT/PATCH/DELETE`

| Endpoint | Método | Descrição | Status |
|----------|--------|-----------|--------|
| `/register` | POST | Criar conta | ✅ Completo |
| `/login` | POST | Autenticar | ✅ Completo |
| `/social-login` | POST | Login social (Google server-side; Facebook/Apple em backlog) | 🟡 Parcial |
| `/refresh` | POST | Renovar token | ✅ Completo |
| `/logout` | POST | Revogar token | ✅ Completo |
| `/forgot-password` | POST | Solicitar reset | ✅ Completo |
| `/reset-password` | POST | Resetar senha | ✅ Completo |
| `/me` | GET | Perfil atual | ✅ Completo |

### Users (`/api/v1/users`)

| Endpoint | Método | Descrição | Status |
|----------|--------|-----------|--------|
| `/me` | GET | Perfil + stats | ✅ Completo |
| `/me` | PATCH | Atualizar perfil | ✅ Completo |
| `/me/avatar` | POST | Upload avatar |  Stub (S3/R2) |

### Exercises (`/api/v1/exercises`)

| Endpoint | Método | Descrição | Status |
|----------|--------|-----------|--------|
| `/` | GET | Listar (com filtros) | ✅ Completo |
| `/muscle-groups` | GET | Grupos musculares | ✅ Completo |
| `/` | POST | Criar custom | ✅ Completo |

### Sync (`/api/v1/sync`)

| Endpoint | Método | Descrição | Status |
|----------|--------|-----------|--------|
| `/push` | POST | Push mudanças | ✅ Completo |
| `/pull` | GET | Pull mudanças | ✅ Completo |
| `/resolve` | POST | Resolver conflito | 🟡 Parcial |
| `/status` | GET | Status sync | ✅ Completo |

### Premium & Analytics (`/api/v1`)

| Endpoint | Método | Descrição | Status |
|----------|--------|-----------|--------|
| `/premium/status` | GET | Status da assinatura do usuário | ✅ Completo |
| `/premium/webhook/revenuecat` | POST | Webhook de billing (RevenueCat) | ✅ Completo |
| `/analytics/summary` | GET | Resumo avançado de treinos | ✅ Completo |
| `/analytics/exercise/{exercise_id}/progress` | GET | Progressão por exercício + 1RM estimado | ✅ Completo |
| `/analytics/heatmap` | GET | Frequência de treino por dia | ✅ Completo |
| `/analytics/weekly-volume` | GET | Volume semanal consolidado | ✅ Completo |
| `/analytics/muscle-group-distribution` | GET | Distribuição por grupo muscular | ✅ Completo |
| `/analytics/plateau-detection` | GET | Detecção de platô por exercício (risco + recomendação) | ✅ Completo |

> Endpoints de analytics são protegidos por premium guard e retornam **402** quando o usuário não possui assinatura ativa.

### Social & Community (`/api/v1`)

| Endpoint | Método | Descrição | Status |
|----------|--------|-----------|--------|
| `/social/feed` | GET | Feed social (recent/trending/following) | ✅ Completo |
| `/social/workouts/{workout_session_id}/share` | POST | Compartilhar treino no feed | ✅ Completo |
| `/social/workouts/{workout_session_id}/like` | POST | Curtir/Descurtir treino compartilhado | ✅ Completo |
| `/social/follow/{target_user_id}` | POST | Seguir/Deixar de seguir usuário | ✅ Completo |
| `/social/users/{target_user_id}` | GET | Perfil social público | ✅ Completo |
| `/community/templates` | GET | Listar templates da comunidade | ✅ Completo |
| `/community/templates` | POST | Publicar template na comunidade | ✅ Completo |
| `/community/templates/{template_id}/clone` | POST | Clonar template da comunidade | ✅ Completo |

### Referrals (`/api/v1`)

| Endpoint | Método | Descrição | Status |
|----------|--------|-----------|--------|
| `/referrals/me` | GET | Dashboard de indicação do usuário | ✅ Completo |
| `/referrals/redeem` | POST | Resgatar código de indicação | ✅ Completo |

### Marketplace (`/api/v1`)

| Endpoint | Método | Descrição | Status |
|----------|--------|-----------|--------|
| `/marketplace/professionals` | GET | Listar profissionais com filtros | ✅ MVP |
| `/marketplace/professionals/{professional_id}` | GET | Detalhe público do profissional | ✅ MVP |
| `/marketplace/professionals/me` | GET | Ler perfil profissional do usuário logado | ✅ MVP |
| `/marketplace/professionals/me` | POST | Criar/atualizar perfil profissional | ✅ MVP |

### Consultations (`/api/v1`)

| Endpoint | Método | Descrição | Status |
|----------|--------|-----------|--------|
| `/consultations` | GET | Listar consultorias do usuário (cliente/profissional) | ✅ MVP |
| `/consultations` | POST | Criar nova consultoria com profissional | ✅ MVP |
| `/consultations/{consultation_id}` | GET | Detalhe da consultoria | ✅ MVP |
| `/consultations/{consultation_id}/messages` | GET | Histórico do chat | ✅ MVP |
| `/consultations/{consultation_id}/messages` | POST | Enviar mensagem no chat | ✅ MVP |
| `/consultations/{consultation_id}/video-call` | POST | Gerar link de chamada (mock provider) | ✅ MVP |
| `/professional/dashboard` | GET | Dashboard operacional do profissional | ✅ MVP |

### White-label (`/api/v1`)

| Endpoint | Método | Descrição | Status |
|----------|--------|-----------|--------|
| `/whitelabel/config/me` | GET | Ler configuração white-label do usuário atual | ✅ MVP |
| `/whitelabel/config/me` | POST | Criar/atualizar configuração white-label | ✅ MVP |
| `/whitelabel/config/{gym_slug}` | GET | Resolver configuração pública por slug | ✅ MVP |

### Admin (`/api/v1/admin`)

| Endpoint | Método | Descrição | Status |
|----------|--------|-----------|--------|
| `/users` | GET | Listar usuários | ✅ Completo |
| `/users/{id}` | GET/DELETE | Gerenciar usuário | ✅ Completo |
| `/exercises` | GET/POST | Gerenciar exercícios | ✅ Completo |
| `/exercises/{id}` | DELETE | Deletar exercício | ✅ Completo |
| `/muscle-groups` | GET | Grupos musculares | ✅ Completo |
| `/metrics` | GET | Métricas do sistema | ✅ Completo |

### Health (`/api/v1/health`)

| Endpoint | Método | Descrição | Status |
|----------|--------|-----------|--------|
| `/health` | GET | Health check + DB | ✅ Completo |
| `/health/metrics` | GET | Snapshot operacional (401/403/5xx, latência p95) | ✅ Completo |

---

## 🗄️ Database

### Tabelas

| Tabela | Descrição |
|--------|-----------|
| `users` | Usuários registrados |
| `muscle_groups` | Grupos musculares (8) |
| `exercises` | Biblioteca de exercícios (80+) |
| `user_levels` | Nível/XP por usuário |
| `password_reset_tokens` | Tokens de reset de senha |
| `workout_sessions` | Sessões de treino sincronizadas |
| `workout_session_exercises` | Exercícios por sessão |
| `sync_log` | Log de operações pendentes |
| `shared_workouts` | Treinos compartilhados no feed |
| `shared_workout_likes` | Curtidas de treinos compartilhados |
| `user_follows` | Relação seguidor/seguido |
| `community_templates` | Templates publicados na comunidade |
| `referral_codes` | Códigos de indicação por usuário |
| `referral_claims` | Resgates de indicação e recompensas |
| `professional_profiles` | Perfis profissionais do marketplace |
| `consultations` | Contratos de consultoria online entre aluno e profissional |
| `consultation_messages` | Mensagens de chat das consultorias |
| `gym_brandings` | Configurações white-label por academia |

### Migrations

```bash
# Criar nova migration
docker compose run --rm api alembic revision --autogenerate -m "description"

# Aplicar migrations
make db-migrate

# Seed RBAC permissions (idempotente)
make db-seed-permissions

# Rollback
make db-migrate-down
```

### Seed Data

- **8 muscle groups** inseridos automaticamente
- **80+ exercícios** inseridos automaticamente
- **Permissões RBAC** inseridas automaticamente (idempotente)
- **Dashboard admin baseline** inserido automaticamente (gym + owner admin, idempotente)
- **20 workout templates globais** inseridos automaticamente (idempotente)
- **Descrições de exercícios** completadas automaticamente quando faltarem
- **Imagens de exercícios** sincronizadas automaticamente quando faltarem URLs remotas
- Seeds rodam no startup da API (`run_runtime_seeds`) quando `SEED_AUTO_ENABLED=true`
- Ajuste os dados do admin geral via variáveis:
  - `SEED_DASHBOARD_GYM_NAME`
  - `SEED_DASHBOARD_GYM_SLUG`
  - `SEED_DASHBOARD_ADMIN_NAME`
  - `SEED_DASHBOARD_ADMIN_EMAIL` (padrão `admin@example.com`; troque em produção)
  - `SEED_DASHBOARD_ADMIN_PASSWORD`

---

## 🐳 Docker

### Serviços

| Serviço | Porta | Descrição |
|---------|-------|-----------|
| `api` | 8000 | FastAPI application |
| `postgres` | 5432 | PostgreSQL 16 |
| `postgres-backup` | - | Backup automático para `./backups/postgres` |
| `redis` | 6379 | Redis 7 (cache + queue) |
| `pgadmin` | 5050 | PgAdmin 4 (dev only) |
| `nginx` | 80/443 | Reverse proxy (prod only) |

### Arquivos de Configuração

| Arquivo | Descrição |
|---------|-----------|
| `.env.development` | Configs dev (commit safe) |
| `.env.production` | Configs prod (NÃO commit) |
| `.env.test` | Configs teste (commit safe) |
| `.env.example` | Template documentado |

### Comandos Make

```bash
make help    # Lista todos os comandos
```

| Comando | Descrição |
|---------|-----------|
| `make dev` | Sobe ambiente dev |
| `make prod` | Sobe ambiente prod |
| `make test` | Sobe ambiente teste |
| `make test-run` | Roda pytest |
| `make db-migrate` | Alembic upgrade head |
| `make db-seed-permissions` | Fallback manual do seed RBAC (normalmente automático no startup) |
| `make db-shell` | Abre psql |
| `make db-reset` | Reset banco completo |
| `make staging-gate` | Smoke gate de staging (login → tenant → operação → logout) |
| `make privacy-maintenance` | Job de retenção/anonimização LGPD |
| `make lint` | Ruff check |
| `make format` | Ruff format |
| `make clean` | Remove containers + volumes |
| `make swagger` | Abre Swagger UI |

---

## 📁 Project Structure

```
api/
├── app/
│   ├── core/
│   │   ├── config.py           # Pydantic settings
│   │   ├── database.py         # SQLAlchemy engine + seed
│   │   ├── dependencies.py     # Auth dependency
│   │   └── seed_data.py        # 80 exercises + 8 muscle groups
│   ├── models/
│   │   ├── auth.py             # Pydantic schemas (auth)
│   │   ├── exercise.py         # SQLModel tables (exercises)
│   │   ├── password_reset.py   # Reset token model
│   │   ├── profile.py          # Pydantic schemas (profile)
│   │   ├── sync.py             # Pydantic schemas (sync)
│   │   ├── user.py             # SQLModel table (users)
│   │   ├── user_level.py       # SQLModel table (levels)
│   │   └── workout.py          # SQLModel tables (sessions, sync)
│   ├── routers/
│   │   ├── admin.py            # Admin dashboard endpoints
│   │   ├── auth.py             # Auth endpoints
│   │   ├── exercises.py        # Exercise library endpoints
│   │   ├── health.py           # Health check
│   │   ├── premium.py          # Premium + analytics + webhook
│   │   ├── sync.py             # Sync endpoints
│   │   └── users.py            # User profile endpoints
│   ├── services/
│   │   └── auth_service.py     # JWT + bcrypt utilities
│   └── main.py                 # FastAPI app factory
├── alembic/
│   ├── env.py                  # Alembic config
│   └── script.py.mako          # Migration template
├── scripts/
│   ├── init-db.sql             # DB initialization
│   ├── nginx.conf              # Nginx reverse proxy
│   └── certs/                  # SSL certificates (prod)
├── tests/                      # Test directory
├── Dockerfile                  # Multi-stage build
├── docker-compose.yml          # Dev stack
├── docker-compose.override.yml # Dev overrides
├── docker-compose.production.yml # Prod config
├── Makefile                    # Common commands
├── pyproject.toml              # Dependencies
├── .env.example                # Config template
├── .env.development            # Dev config
├── .env.production             # Prod config
├── .env.test                   # Test config
├── .dockerignore
└── .gitignore
```

---

## 🔐 Security

- **JWT Authentication** — Access (60min) + Refresh (30 days) tokens
- **Cookie Auth + CSRF** — Dashboard com cookie httpOnly + header CSRF em mutações
- **Password Hashing** — bcrypt com passlib
- **Rate Limiting** — slowapi (60 req/min padrão)
- **CORS** — Configurável por ambiente
- **Admin Auth** — Secret token para endpoints admin
- **Password Reset** — Token hash com expiração de 1h
- **Observability** — métricas HTTP para alertas (`/health/metrics` + scripts de gate/alert)

### Environment Variables Sensíveis

| Variável | Produção |
|----------|----------|
| `SECRET_KEY` | Gerar com `secrets.token_urlsafe(64)` |
| `DATABASE_URL` | Usar credenciais fortes |
| `POSTGRES_PASSWORD` | Senha forte |
| `ADMIN_SECRET` | Definir no `.env` e rotacionar periodicamente |
| `RATE_LIMIT_PER_MINUTE` | Limite global por IP/token |
| `AUTH_RATE_LIMIT` | Limite específico para endpoints de autenticação |
| `SYNC_RATE_LIMIT` | Limite específico para endpoints de sincronização |
| `ADMIN_RATE_LIMIT` | Limite específico para endpoints administrativos |
| `RUNTIME_SCHEMA_SYNC` | Em produção, preferir `false` (usar migrations) |

---

## 🧪 Testing

```bash
# Ambiente de teste
make test

# Rodar testes
make test-run

# Com coverage
docker compose --env-file .env.test run --rm api pytest -v --cov=app --cov-report=html
```

---

## 📊 API Stats (Swagger)

Swagger UI em `/api/v1/docs` inclui:
- ✅ Documentação automática de todos os endpoints
- ✅ Schemas Pydantic documentados
- ✅ Tags organizadas (Auth, Users, Exercises, Sync, Premium & Analytics, Admin, Health)
- ✅ Botão "Try it out" para testar
- ✅ Filtro de busca
- ✅ Duração de requests

---

## 🗺️ Roadmap API

### Phase 1 — MVP API ✅

- [x] Register, login, refresh, logout
- [x] Password reset flow
- [x] User profile CRUD
- [x] Exercise library (80 exercises)
- [x] Sync push/pull
- [x] Sync resolve (parcial por entidade)
- [x] Admin dashboard
- [x] Docker + Makefile
- [x] Swagger UI

### Phase 2 — Retention API ✅

- [x] Base de suporte para retention app-side (seed/infra/endpoints MVP)

### Phase 3 — Premium & Cloud ✅

- [x] RevenueCat webhook
- [x] Advanced analytics endpoints
- [x] 1RM estimation
- [x] Volume heatmap
- [x] Guard premium com resposta 402
- [x] Escopo de sync cloud da fase consolidado

### Phase 4 — Growth API ✅

- [x] Referral program
- [x] Social feed
- [x] Community templates

### Phase 5 — MicroSaaS API ✅

- [x] Professional marketplace
- [x] Online consultations
- [x] Progression suggestions (AI Coach base)
- [x] Plateau detection
- [x] White-label por academia (branding por slug)

### Hardening Pós-Phases (P0–P2) ✅

- [x] P0: Social login server-side validado (Google), patch crítico de perfil, admin auth sem hardcode
- [x] P1: Response envelope + rate limit global reativados, controle de runtime schema sync
- [x] P2: Rate limit por domínio (auth/sync/admin), normalização de e-mail, refresh mais seguro, rotação de reset token

---

## 🤝 Contributing

1. Fork o repositório
2. Crie sua branch (`git checkout -b feature/feature-name`)
3. Commit (`git commit -m 'feat: add feature'`)
4. Push (`git push origin feature/feature-name`)
5. Abra um Pull Request

---

## 📄 License

MIT License — see LICENSE file.

---

<div align="center">

**IronLog API** — *Backend para o app de treino mais simples do Brasil*

</div>
