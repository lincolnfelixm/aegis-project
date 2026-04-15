.PHONY: help setup dev stop test lint build clean prod logs

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-15s\033[0m %s\n", $$1, $$2}'

# ---------- Setup ----------

setup: ## First-time setup (copy .env, build, start)
	@test -f .env || cp .env.example .env
	docker compose build
	docker compose up -d
	@echo "\n✓ SOC AI Toolkit running"
	@echo "  Frontend: http://localhost:5173"
	@echo "  API docs: http://localhost:8000/docs"
	@echo "  Health:   http://localhost:8000/health"

# ---------- Dev ----------

dev: ## Start all services in dev mode
	docker compose up -d

stop: ## Stop all services
	docker compose down

logs: ## Tail backend logs
	docker compose logs -f backend

# ---------- Quality ----------

test: ## Run backend tests
	cd backend && python -m pytest tests/ -v --tb=short -p no:cacheprovider

lint: ## Lint backend + type-check frontend
	cd backend && ruff check . && ruff format --check .
	cd frontend && npx tsc --noEmit

lint-fix: ## Auto-fix backend lint issues
	cd backend && ruff check --fix . && ruff format .

# ---------- Build ----------

build: ## Build Docker images
	docker compose build

prod: ## Start in production mode
	docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build

# ---------- Cleanup ----------

clean: ## Remove containers, volumes, and cached files
	docker compose down -v
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name node_modules -exec rm -rf {} + 2>/dev/null || true

# ---------- Database ----------

db-migrate: ## Run Alembic migrations
	cd backend && alembic upgrade head

db-revision: ## Create new migration (use: make db-revision MSG="add_xyz")
	cd backend && alembic revision --autogenerate -m "$(MSG)"
