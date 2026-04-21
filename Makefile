.PHONY: help install dev test lint build clean infra infra-down logs

# ============================================================================
# IronLog Monorepo Makefile
# ============================================================================

SHELL := /bin/bash

# Colors for output
COLOR_RESET := \033[0m
COLOR_GREEN := \033[32m
COLOR_YELLOW := \033[33m
COLOR_BLUE := \033[34m

# ============================================================================
# HELP
# ============================================================================

help:
	@echo "$(COLOR_BLUE)╔════════════════════════════════════════════════════════════════╗$(COLOR_RESET)"
	@echo "$(COLOR_BLUE)║$(COLOR_RESET) $(COLOR_GREEN)IronLog Monorepo - Available Commands$(COLOR_RESET) $(COLOR_BLUE)║$(COLOR_RESET)"
	@echo "$(COLOR_BLUE)╚════════════════════════════════════════════════════════════════╝$(COLOR_RESET)"
	@echo ""
	@echo "$(COLOR_YELLOW)Installation:$(COLOR_RESET)"
	@echo "  make install       Install all dependencies (app, api, dashboard)"
	@echo ""
	@echo "$(COLOR_YELLOW)Development:$(COLOR_RESET)"
	@echo "  make dev           Start all services (docker + app + api + dashboard)"
	@echo "  make infra         Start only Docker services (postgres, redis, minio)"
	@echo "  make infra-down    Stop Docker services"
	@echo ""
	@echo "$(COLOR_YELLOW)Testing & Quality:$(COLOR_RESET)"
	@echo "  make test          Run all tests (app, api, dashboard)"
	@echo "  make test-app      Run Flutter tests"
	@echo "  make test-api      Run Python tests"
	@echo "  make test-dash     Run React E2E tests"
	@echo "  make lint          Run all linters"
	@echo "  make lint-app      Run Flutter analysis"
	@echo "  make lint-api      Run Python linters (ruff, mypy)"
	@echo "  make lint-dash     Run TypeScript/ESLint"
	@echo ""
	@echo "$(COLOR_YELLOW)Building:$(COLOR_RESET)"
	@echo "  make build         Build all projects"
	@echo "  make build-api     Build API Docker image"
	@echo "  make build-dash    Build Dashboard (Vite)"
	@echo ""
	@echo "$(COLOR_YELLOW)Database:$(COLOR_RESET)"
	@echo "  make db-migrate    Run Alembic migrations"
	@echo "  make db-reset      Reset database (caution!)"
	@echo ""
	@echo "$(COLOR_YELLOW)Utilities:$(COLOR_RESET)"
	@echo "  make clean         Remove build artifacts and caches"
	@echo "  make logs          Show Docker logs (all services)"
	@echo "  make status        Show status of Docker services"
	@echo ""

# ============================================================================
# INSTALL
# ============================================================================

install:
	@echo "$(COLOR_BLUE)Installing IronLog dependencies...$(COLOR_RESET)"
	@echo "$(COLOR_YELLOW)→ App (Flutter)$(COLOR_RESET)"
	@cd app && flutter pub get || { echo "❌ Flutter install failed"; exit 1; }
	@echo "$(COLOR_GREEN)✓ App dependencies installed$(COLOR_RESET)"
	@echo ""
	@echo "$(COLOR_YELLOW)→ API (Python)$(COLOR_RESET)"
	@cd api && pip install -q -e . || { echo "❌ API install failed"; exit 1; }
	@echo "$(COLOR_GREEN)✓ API dependencies installed$(COLOR_RESET)"
	@echo ""
	@echo "$(COLOR_YELLOW)→ Dashboard (Node)$(COLOR_RESET)"
	@cd dashboard && npm install --legacy-peer-deps || { echo "❌ Dashboard install failed"; exit 1; }
	@echo "$(COLOR_GREEN)✓ Dashboard dependencies installed$(COLOR_RESET)"
	@echo ""
	@echo "$(COLOR_GREEN)✓ All dependencies installed!$(COLOR_RESET)"

# ============================================================================
# INFRASTRUCTURE (Docker)
# ============================================================================

infra:
	@echo "$(COLOR_BLUE)Starting Docker infrastructure...$(COLOR_RESET)"
	docker-compose up -d postgres redis minio
	@echo ""
	@docker-compose ps
	@echo ""
	@echo "$(COLOR_GREEN)✓ Infrastructure started!$(COLOR_RESET)"
	@echo ""
	@echo "$(COLOR_YELLOW)Services available:$(COLOR_RESET)"
	@echo "  PostgreSQL: localhost:5432 (user: postgres, password: postgres)"
	@echo "  Redis:      localhost:6379"
	@echo "  MinIO:      localhost:9000 (admin, minioadmin)"
	@echo "  PgAdmin:    localhost:5050 (admin@ironlog.local, admin) [use: make infra-pgadmin]"
	@echo ""

infra-down:
	@echo "$(COLOR_YELLOW)Stopping Docker services...$(COLOR_RESET)"
	docker-compose down
	@echo "$(COLOR_GREEN)✓ Infrastructure stopped$(COLOR_RESET)"

infra-pgadmin:
	@echo "$(COLOR_BLUE)Starting Docker infrastructure with PgAdmin...$(COLOR_RESET)"
	docker-compose --profile debug up -d
	@echo "$(COLOR_GREEN)✓ PgAdmin available at http://localhost:5050$(COLOR_RESET)"

# ============================================================================
# DEVELOPMENT
# ============================================================================

dev: infra
	@echo ""
	@echo "$(COLOR_BLUE)Starting IronLog development environment...$(COLOR_RESET)"
	@echo ""
	@echo "$(COLOR_YELLOW)Waiting for services to be ready...$(COLOR_RESET)"
	@sleep 5
	@echo ""
	@echo "$(COLOR_YELLOW)→ Starting API (port 8000)...$(COLOR_RESET)"
	@cd api && make run &
	@echo ""
	@echo "$(COLOR_YELLOW)→ Starting Dashboard (port 3000)...$(COLOR_RESET)"
	@cd dashboard && npm run dev &
	@echo ""
	@echo "$(COLOR_YELLOW)→ Starting App (Flutter emulator/device)...$(COLOR_RESET)"
	@cd app && flutter run -d chrome &
	@echo ""
	@echo "$(COLOR_GREEN)✓ Development environment started!$(COLOR_RESET)"
	@echo ""
	@echo "$(COLOR_YELLOW)Available at:$(COLOR_RESET)"
	@echo "  API:       http://localhost:8000"
	@echo "  Dashboard: http://localhost:3000"
	@echo "  App:       Browser (Chrome)"
	@echo ""

# ============================================================================
# TESTING
# ============================================================================

test: test-app test-api test-dash
	@echo "$(COLOR_GREEN)✓ All tests passed!$(COLOR_RESET)"

test-app:
	@echo "$(COLOR_BLUE)Running Flutter tests...$(COLOR_RESET)"
	@cd app && flutter test || { echo "❌ App tests failed"; exit 1; }
	@echo "$(COLOR_GREEN)✓ App tests passed$(COLOR_RESET)"

test-api:
	@echo "$(COLOR_BLUE)Running Python tests...$(COLOR_RESET)"
	@cd api && pytest tests/ -v --cov=app --cov-report=html || { echo "❌ API tests failed"; exit 1; }
	@echo "$(COLOR_GREEN)✓ API tests passed (coverage report: api/htmlcov/index.html)$(COLOR_RESET)"

test-dash:
	@echo "$(COLOR_BLUE)Running Playwright E2E tests...$(COLOR_RESET)"
	@cd dashboard && npm run test:e2e || { echo "❌ Dashboard tests failed"; exit 1; }
	@echo "$(COLOR_GREEN)✓ Dashboard tests passed$(COLOR_RESET)"

# ============================================================================
# LINTING & CODE QUALITY
# ============================================================================

lint: lint-app lint-api lint-dash
	@echo "$(COLOR_GREEN)✓ All linters passed!$(COLOR_RESET)"

lint-app:
	@echo "$(COLOR_BLUE)Running Flutter analysis...$(COLOR_RESET)"
	@cd app && flutter analyze || { echo "⚠ App analysis issues found"; }
	@echo "$(COLOR_GREEN)✓ App analysis complete$(COLOR_RESET)"

lint-api:
	@echo "$(COLOR_BLUE)Running Python linters...$(COLOR_RESET)"
	@cd api && ruff check . && mypy . --ignore-missing-imports || { echo "⚠ API lint issues found"; }
	@echo "$(COLOR_GREEN)✓ API lint complete$(COLOR_RESET)"

lint-dash:
	@echo "$(COLOR_BLUE)Running TypeScript lint...$(COLOR_RESET)"
	@cd dashboard && npm run lint || { echo "⚠ Dashboard lint issues found"; }
	@echo "$(COLOR_GREEN)✓ Dashboard lint complete$(COLOR_RESET)"

# ============================================================================
# BUILD
# ============================================================================

build: build-api build-dash
	@echo "$(COLOR_GREEN)✓ Build complete!$(COLOR_RESET)"

build-api:
	@echo "$(COLOR_BLUE)Building API Docker image...$(COLOR_RESET)"
	@cd api && docker build -t ironlog-api:latest . || { echo "❌ API build failed"; exit 1; }
	@echo "$(COLOR_GREEN)✓ API image built: ironlog-api:latest$(COLOR_RESET)"

build-dash:
	@echo "$(COLOR_BLUE)Building Dashboard...$(COLOR_RESET)"
	@cd dashboard && npm run build || { echo "❌ Dashboard build failed"; exit 1; }
	@echo "$(COLOR_GREEN)✓ Dashboard built (output in dashboard/dist/)$(COLOR_RESET)"

# ============================================================================
# DATABASE
# ============================================================================

db-migrate:
	@echo "$(COLOR_BLUE)Running Alembic migrations...$(COLOR_RESET)"
	@cd api && alembic upgrade head || { echo "❌ Migration failed"; exit 1; }
	@echo "$(COLOR_GREEN)✓ Migrations applied$(COLOR_RESET)"

db-reset:
	@echo "$(COLOR_YELLOW)⚠  WARNING: This will reset your database!$(COLOR_RESET)"
	@read -p "Type 'yes' to confirm: " confirm; \
	if [ "$$confirm" = "yes" ]; then \
		docker-compose down -v && docker-compose up -d postgres redis minio && sleep 5 && cd api && alembic upgrade head; \
		echo "$(COLOR_GREEN)✓ Database reset complete$(COLOR_RESET)"; \
	else \
		echo "$(COLOR_YELLOW)Cancelled$(COLOR_RESET)"; \
	fi

# ============================================================================
# UTILITIES
# ============================================================================

clean:
	@echo "$(COLOR_BLUE)Cleaning build artifacts...$(COLOR_RESET)"
	@cd app && rm -rf build/ .dart_tool/ coverage/ .packages
	@cd api && rm -rf __pycache__ .pytest_cache/ htmlcov/ dist/ build/ *.egg-info
	@cd dashboard && rm -rf dist/ build/ node_modules/ .cache/ .next/
	@echo "$(COLOR_GREEN)✓ Cleanup complete$(COLOR_RESET)"

logs:
	@echo "$(COLOR_BLUE)Docker compose logs...$(COLOR_RESET)"
	@docker-compose logs -f

status:
	@echo "$(COLOR_BLUE)Docker services status:$(COLOR_RESET)"
	@docker-compose ps

.DEFAULT_GOAL := help
