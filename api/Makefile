# ── IronLog API — Makefile ──
#
# Development workflow:
#   1. make infra      (inicia PostgreSQL + Redis via Docker)
#   2. make run        (inicia API local via venv na porta 8001)
#   3. make swagger    (abre Swagger UI no navegador)

SHELL := /bin/bash
COMPOSE_FILES := -f docker-compose.yml

# ── Infrastructure (Docker) ──

.PHONY: infra up-infra down-infra infra-logs infra-status

## Start PostgreSQL + Redis containers
infra up-infra:
	docker compose $(COMPOSE_FILES) up -d

## Stop infrastructure containers
down-infra:
	docker compose $(COMPOSE_FILES) down

## View container logs
infra-logs:
	docker compose $(COMPOSE_FILES) logs -f

## Show container status
infra-status:
	docker compose $(COMPOSE_FILES) ps

# ── API (Local via venv) ──

.PHONY: run dev test lint format clean

## Run API locally (requires active venv)
run dev:
	@echo "Starting API on http://localhost:9500..."
	@echo "Swagger UI: http://localhost:9500/api/v1/docs"
	@. venv/bin/activate && uvicorn app.main:app --reload --host 0.0.0.0 --port 9500

## Run tests (requires active venv)
test:
	@. venv/bin/activate && pytest -v tests/

## Run tests with coverage
test-cov:
	@. venv/bin/activate && pytest -v --cov=app --cov-report=term-missing tests/

## Run linter (ruff)
lint:
	@. venv/bin/activate && ruff check app/

## Run formatter (ruff)
format:
	@. venv/bin/activate && ruff format app/

## Remove venv and clean cache
clean:
	rm -rf venv/ __pycache__/ .pytest_cache/ .ruff_cache/ *.db

# ── Database ──

.PHONY: db-migrate db-migrate-down db-reset db-seed-permissions db-shell db-backup staging-gate privacy-maintenance

## Run Alembic migrations
db-migrate:
	@. venv/bin/activate && alembic upgrade head

## Rollback last migration
db-migrate-down:
	@. venv/bin/activate && alembic downgrade -1

## Reset database (drop + recreate + migrate)
db-reset:
	@. venv/bin/activate && alembic downgrade base && alembic upgrade head

## Seed RBAC permissions (idempotent)
db-seed-permissions:
	@. venv/bin/activate && python -m app.scripts.seed_permissions

## Open PostgreSQL shell
db-shell:
	docker compose $(COMPOSE_FILES) exec postgres psql -U postgres -d ironlog

## Backup database
db-backup:
	@mkdir -p backups
	docker compose $(COMPOSE_FILES) exec postgres pg_dump -U postgres ironlog > backups/ironlog_$$(date +%Y%m%d_%H%M%S).sql

# ── Workers (Celery) ──

.PHONY: worker beat ping

## Run a Celery worker locally (requires venv + REDIS_URL reachable)
worker:
	@. venv/bin/activate && celery -A app.workers worker -l info

## Run the Celery beat scheduler locally
beat:
	@. venv/bin/activate && celery -A app.workers beat -l info

## Smoke-test the worker by dispatching the ping task
ping:
	@. venv/bin/activate && celery -A app.workers call ironlog.ping

# ── Utils ──

.PHONY: shell swagger ps help

## Open Python shell with API context
shell:
	@. venv/bin/activate && python -c "from app.main import app; print('API ready!')"

## Open Swagger UI in browser
swagger:
	@echo "Opening Swagger UI..."
	@xdg-open http://localhost:9500/api/v1/docs 2>/dev/null || open http://localhost:9500/api/v1/docs 2>/dev/null || echo "Open: http://localhost:9500/api/v1/docs"

## Show running containers
ps:
	docker compose $(COMPOSE_FILES) ps

## Show this help
help:
	@echo "IronLog API — Development Commands"
	@echo ""
	@echo "  Setup:"
	@echo "    make infra          Start PostgreSQL + Redis"
	@echo "    make down-infra     Stop infrastructure"
	@echo ""
	@echo "  API (local via venv):"
	@echo "    make run            Start API on port 8001"
	@echo "    make swagger        Open Swagger UI"
	@echo ""
	@echo "  Database:"
	@echo "    make db-migrate           Run Alembic migrations"
	@echo "    make db-migrate-down      Rollback last migration"
	@echo "    make db-reset             Reset database"
	@echo "    make db-shell             Open PostgreSQL shell"
	@echo "    make db-backup            Backup database"
	@echo ""
	@echo "  Testing & Quality:"
	@echo "    make test           Run tests"
	@echo "    make test-cov       Run tests with coverage"
	@echo "    make lint           Run ruff check"
	@echo "    make format         Run ruff format"
	@echo ""
	@echo "    make clean          Remove venv and cache"
	@echo "    make help           Show this help"
## Run staging smoke gate (requires STAGING_* env vars)
staging-gate:
	@. venv/bin/activate && python scripts/staging_gate.py

## Run privacy retention/anonymization jobs once
privacy-maintenance:
	@. venv/bin/activate && python -m app.scripts.privacy_maintenance --run-once
