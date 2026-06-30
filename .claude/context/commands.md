# Commands

> Apenas comandos reais verificados no projeto. Não inventados.

## Install

### API (Python)
```bash
# De api/
python -m venv venv
source venv/bin/activate          # Linux/macOS
pip install -e ".[dev]"           # ou: pip install -r requirements.txt (se existir)
```

### Dashboard (Node.js)
```bash
# De dashboard/
npm install
```

### Mobile (Flutter)
```bash
# De app/
flutter pub get
flutter pub run build_runner build --delete-conflicting-outputs  # code generation
```

## Development

### API
```bash
# De api/ com venv ativo
make infra          # Sobe PostgreSQL + Redis via Docker
make dev            # API em http://localhost:9500 (hot reload)
make run            # Alias para dev
make swagger        # Abre Swagger UI no browser
```

### Dashboard
```bash
# De dashboard/
npm run dev         # Dev server (Vite)
```

### Mobile
```bash
# De app/
flutter run         # Rodar em device/emulator conectado
```

## Build

### API
```bash
# Não há build explícito — API roda diretamente via uvicorn
docker compose -f docker-compose.production.yml build  # Build Docker para produção
```

### Dashboard
```bash
# De dashboard/
npm run build       # tsc + vite build → dist/
npm run preview     # Preview do build local
```

### Mobile
```bash
# De app/
flutter build apk               # Android APK
flutter build appbundle         # Android AAB (Play Store)
flutter build ios               # iOS (requer macOS)
```

## Test

### API
```bash
# De api/ com venv ativo
make test           # pytest -v tests/
make test-cov       # pytest --cov=app --cov-report=term-missing tests/
```

### Dashboard
```bash
# De dashboard/
npm run test:e2e          # Playwright (headless)
npm run test:e2e:headed   # Playwright (com browser visível)
```

### Mobile
```bash
# De app/
flutter test        # Testes unitários e widget
```

## Lint

### API
```bash
# De api/ com venv ativo
make lint           # ruff check app/
```

### Dashboard
```bash
# De dashboard/
npm run lint        # eslint . --ext ts,tsx
```

### Mobile
```bash
# De app/
flutter analyze     # Análise estática Dart
```

## Format

### API
```bash
# De api/ com venv ativo
make format         # ruff format app/
```

### Dashboard
```bash
# Não há script de format configurado — usar editor com prettier plugin
```

## Database

```bash
# De api/ com venv ativo
make db-migrate         # alembic upgrade head
make db-migrate-down    # alembic downgrade -1 (rollback último)
make db-reset           # ⚠️ DROP + recreate (DEV ONLY)
make db-seed-permissions # Seed RBAC (idempotente)
make db-shell           # PostgreSQL shell via Docker
make db-backup          # Backup para backups/ironlog_YYYYMMDD_HHMMSS.sql
```

## Docker

```bash
# De api/
make infra          # docker compose up -d (PostgreSQL + Redis)
make down-infra     # docker compose down
make infra-logs     # docker compose logs -f
make infra-status   # docker compose ps
make ps             # Alias para status

# Produção (de api/)
docker compose -f docker-compose.production.yml up -d
docker compose -f docker-compose.production.yml down
docker compose -f docker-compose.production.yml logs -f
```

## Deploy

```bash
# TBD — CI/CD pipeline não configurado ainda
# Ver api/docker-compose.production.yml para configuração de produção
```

## Troubleshooting

```bash
# Limpar build artifacts (API)
make clean          # Remove venv/, __pycache__/, .pytest_cache/, .ruff_cache/, *.db

# Ver logs da API
make infra-logs

# Status dos containers
make ps

# Abrir shell Python com contexto da API
make shell

# Reset completo do banco (DEV ONLY — DESTRUTIVO)
make db-reset
```
