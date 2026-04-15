# Contributing to SOC AI Toolkit

Thanks for your interest in contributing! This guide covers the dev setup, workflow, and conventions.

## Development Setup

### Prerequisites

- Docker & Docker Compose v2
- Python 3.12+ (for backend development without Docker)
- Node.js 20+ (for frontend development without Docker)
- Git

### Quick Start (Docker)

```bash
git clone https://github.com/felixm-linux/soc-ai-toolkit.git
cd soc-ai-toolkit
make setup
```

This copies `.env.example` to `.env`, builds all containers, and starts the stack. The frontend runs at `http://localhost:5173` and the API docs at `http://localhost:8000/docs`.

### Local Development (without Docker)

**Backend:**

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

**Frontend:**

```bash
cd frontend
npm install
npm run dev
```

You'll need PostgreSQL and Redis running locally, or use Docker for just those services:

```bash
docker compose up -d postgres redis
```

## Project Structure

```
backend/
├── ai/              # AI provider abstraction + prompt templates
├── core/            # Database, cache, auth, middleware
├── modules/         # Feature modules (each with router, service, models, schemas)
│   ├── triage/
│   ├── ioc/
│   ├── rules/
│   ├── mitre/
│   ├── logs/
│   ├── reports/
│   ├── playbooks/
│   └── severity/
├── tests/           # Unit tests + fixtures
└── main.py          # FastAPI app entry point

frontend/
└── src/
    ├── components/  # React components organized by module
    ├── hooks/       # Custom hooks (theme, etc.)
    ├── lib/         # API client, utilities
    └── types/       # TypeScript interfaces
```

## Development Workflow

1. **Create a branch** from `main`:
   ```bash
   git checkout -b feature/your-feature
   ```

2. **Make changes** — follow the code conventions below.

3. **Run checks** before committing:
   ```bash
   make lint   # ruff (backend) + tsc (frontend)
   make test   # pytest
   ```

4. **Open a PR** against `main`. Describe what changed and why.

## Code Conventions

### Backend (Python)

- **Formatter**: `ruff format` (configured in `pyproject.toml`)
- **Linter**: `ruff check` with the rules in `pyproject.toml`
- **Type hints** on all public function signatures
- **Async by default** — all endpoint handlers and service methods are `async`
- **Pydantic schemas** for all request/response models
- **Test naming**: `test_<module>.py` with descriptive `TestClassName` and `test_descriptive_name`

### Frontend (TypeScript)

- **TypeScript strict** — no `any` in committed code
- **Functional components** with hooks
- **Tailwind CSS** for styling — follow existing class patterns
- **API client** lives in `lib/api.ts` — all new endpoints go there
- **Types** in `types/index.ts` — match the backend Pydantic schemas

### Modules

Each backend module follows this pattern:

```
modules/<name>/
├── router.py    # FastAPI router with endpoints
├── service.py   # Business logic (optional for simple modules)
├── models.py    # SQLAlchemy models (optional)
└── schemas.py   # Pydantic request/response schemas (or inline in router)
```

When adding a new module:
1. Create the module directory under `backend/modules/`
2. Register the router in `backend/main.py`
3. Add the frontend page component under `frontend/src/components/<name>/`
4. Wire the route in `frontend/src/app/App.tsx`
5. Add the nav item in `frontend/src/components/common/Layout.tsx`
6. Add types to `frontend/src/types/index.ts` and API methods to `frontend/src/lib/api.ts`

## Running Tests

```bash
# All tests
make test

# Specific test file
cd backend && pytest tests/test_ioc.py -v

# With coverage
cd backend && pytest tests/ --cov=modules --cov-report=term-missing
```

## Adding OSINT Providers

1. Create a new file under `backend/modules/ioc/providers/`
2. Extend `OSINTProvider` ABC from `providers/base.py`
3. Implement `name`, `supported_types`, and `async query()`
4. Register in `providers/__init__.py` → `ALL_PROVIDERS`
5. Add weight in `service.py` → `PROVIDER_WEIGHTS`

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
