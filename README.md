# SOC AI Toolkit

> Unified, open-source platform for SOC analysts — AI-powered alert triage, IoC enrichment, detection rule generation, MITRE ATT&CK mapping, log parsing, report generation, and more.

[![CI](https://github.com/felixm-linux/soc-ai-toolkit/actions/workflows/ci.yml/badge.svg)](https://github.com/felixm-linux/soc-ai-toolkit/actions)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/)
[![React 18](https://img.shields.io/badge/react-18-61dafb.svg)](https://react.dev/)

---

## What is this?

SOC AI Toolkit is the **copilot layer between your security tools and your team**. It's not a SIEM, not a SOAR — it's the intelligence layer that helps analysts work faster and make better decisions.

**Key differentiators:**
- **Pluggable AI** — runs locally via Ollama (llama3.1 8B) with automatic fallback to Anthropic Claude for complex tasks
- **Modular architecture** — 8 independent modules, each solving a real SOC pain point
- **OSINT-powered** — integrates with VirusTotal, AbuseIPDB, Shodan, URLhaus, GreyNoise, and more
- **Multi-format detection rules** — generates Sigma, YARA-L 2.0, KQL, SPL, and EQL from natural language
- **Full-stack** — React frontend with dark mode + FastAPI backend + PostgreSQL + Redis

## Modules

| Module | Endpoint | Description |
|--------|----------|-------------|
| Alert Triage | `/api/v1/triage` | AI-powered alert analysis with 5W2H, IoC extraction, MITRE mapping |
| IoC Enrichment | `/api/v1/ioc` | Multi-source OSINT enrichment with confidence scoring (7 providers) |
| Detection Rules | `/api/v1/rules` | Generate Sigma/YARA-L/KQL/SPL/EQL rules from threat descriptions |
| MITRE ATT&CK | `/api/v1/mitre` | Map behaviors to ATT&CK techniques with kill chain visualization |
| Log Parser | `/api/v1/logs` | Auto-detect and normalize CEF, LEEF, JSON, Syslog, XML, CSV logs |
| Reports | `/api/v1/reports` | Generate professional incident reports and executive summaries |
| Playbooks | `/api/v1/playbooks` | Build IR playbooks with escalation matrix and role assignments |
| Severity | `/api/v1/severity` | Weighted severity classification with SLA and escalation routing |

## Architecture

```
Frontend (React 18 + TypeScript + Tailwind + shadcn/ui)
        │
        │ REST API
        ▼
Backend (FastAPI + Python 3.12)
        │
        ├── AI Layer
        │   ├── Simple tasks → Ollama (local, fast)
        │   └── Complex tasks → Anthropic Claude (cloud, high quality)
        │
        ├── OSINT Providers (parallel async)
        │   └── VirusTotal · AbuseIPDB · Shodan · URLhaus · GreyNoise · IPinfo · OTX
        │
        └── Data Layer
            ├── PostgreSQL 16 (async ORM + Alembic migrations)
            ├── Redis 7 (caching with per-type TTLs)
            └── MinIO (S3-compatible report storage)
```

For detailed architecture diagrams (Mermaid), see [docs/architecture.md](docs/architecture.md).

## Quick Start

```bash
# 1. Clone
git clone https://github.com/felixm-linux/soc-ai-toolkit.git
cd soc-ai-toolkit

# 2. Setup & launch
make setup

# 3. Open
# Frontend: http://localhost:5173
# API docs: http://localhost:8000/docs
# Health:   http://localhost:8000/health
```

Or without Make:

```bash
cp .env.example .env
docker compose up -d
```

### Without Docker

```bash
# Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload

# Frontend
cd frontend
npm install && npm run dev
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18 + TypeScript + Tailwind CSS + shadcn/ui |
| Backend | FastAPI (Python 3.12) + SQLAlchemy + Alembic |
| AI (Local) | Ollama (llama3.1 8B / Mistral 7B) |
| AI (Cloud) | Anthropic Claude API (Sonnet) |
| Database | PostgreSQL 16 |
| Cache | Redis 7 |
| Storage | MinIO (S3-compatible) |
| CI/CD | GitHub Actions (lint, test, build, security scan) |
| Containers | Docker Compose (dev) + multi-stage builds (prod) |

## Deployment

### Development (default)

```bash
make dev          # Start all services with hot-reload
make logs         # Tail backend logs
make test         # Run tests
make lint         # Lint backend + type-check frontend
make stop         # Stop services
```

### Production

```bash
# Build optimized images (multi-stage) and start with Gunicorn + nginx
make prod
```

The production compose override (`docker-compose.prod.yml`) uses:
- **Backend**: Gunicorn with 4 Uvicorn workers, no volume mounts
- **Frontend**: nginx serving static build, API proxying to backend
- **Health checks**: Backend container reports to Docker health system

### Environment Variables

Copy `.env.example` and configure. The toolkit works without any API keys — OSINT providers gracefully degrade, and AI routing falls back between local/cloud.

Key settings:
- `AI_ROUTING_STRATEGY` — `local_first` (default), `cloud_only`, or `local_only`
- `ANTHROPIC_API_KEY` — enables cloud AI for complex tasks
- `VIRUSTOTAL_API_KEY`, `ABUSEIPDB_API_KEY`, etc. — enables OSINT enrichment

## Development

```bash
make help         # Show all available commands
make test         # Backend tests (87 tests)
make lint         # Ruff (backend) + tsc (frontend)
make lint-fix     # Auto-fix lint issues
make db-migrate   # Run Alembic migrations
make clean        # Remove containers, volumes, caches
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for dev setup, code conventions, and how to add new modules or OSINT providers.

## Project Structure

```
soc-ai-toolkit/
├── backend/
│   ├── ai/                 # AI provider abstraction + prompt templates
│   ├── core/               # Database, cache, auth, middleware
│   ├── modules/            # 8 feature modules (router + service + schemas)
│   ├── tests/              # 87 unit tests + fixtures
│   └── main.py             # FastAPI app entry point
├── frontend/
│   └── src/
│       ├── components/     # React components organized by module
│       ├── hooks/          # Custom hooks (theme, etc.)
│       ├── lib/            # Typed API client, utilities
│       └── types/          # TypeScript interfaces
├── docs/                   # Architecture diagrams (Mermaid)
├── scripts/                # Setup + seed scripts
├── docker-compose.yml      # Dev environment
├── docker-compose.prod.yml # Production overrides
├── Makefile                # Dev shortcuts
├── .github/workflows/      # CI pipeline (lint, test, build, security)
├── CONTRIBUTING.md
├── CHANGELOG.md
└── LICENSE
```

## Roadmap

- [x] **Phase 1** — Foundation (Docker, FastAPI, DB, AI Layer, Frontend scaffold)
- [x] **Phase 2** — Core modules (IoC Enrichment, Alert Triage, Rule Generator)
- [x] **Phase 3** — Support modules (MITRE Mapper, Log Parser, Reports, Playbooks, Severity)
- [x] **Phase 4** — Polish (Dashboard metrics, production Docker, CI/CD, docs)

## License

MIT — see [LICENSE](LICENSE).
