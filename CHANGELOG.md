# Changelog

All notable changes to SOC AI Toolkit are documented here. This project follows [Semantic Versioning](https://semver.org/).

## [0.1.0] — 2025-01-15

### Added

**Core Platform**
- FastAPI backend with modular architecture (8 independent security modules)
- React 18 + TypeScript frontend with dark/light theme and responsive layout
- Docker Compose orchestration (6 services: backend, frontend, PostgreSQL, Redis, Ollama, MinIO)
- GitHub Actions CI pipeline (lint, test, build, Docker verification)
- JWT authentication with dev-mode bypass for easy testing
- PostgreSQL 16 with async SQLAlchemy ORM and Alembic migrations
- Redis 7 caching layer with per-type TTLs

**AI Layer**
- Pluggable AI provider abstraction (Ollama + Anthropic Claude)
- Intelligent task-based routing: simple tasks → local, complex tasks → cloud
- Automatic fallback when a provider is unavailable
- Versioned system prompts per module

**Alert Triage Module**
- AI-powered alert analysis with structured 5W2H framework
- Risk scoring (0-100) and severity classification (P1-P4)
- MITRE ATT&CK technique mapping per alert
- IoC extraction from alert data
- Analyst feedback loop (agree/disagree)

**IoC Enrichment Module**
- Parallel async queries across 7 OSINT providers
- VirusTotal, AbuseIPDB, Shodan InternetDB, URLhaus/MalwareBazaar, GreyNoise, IPinfo, AlienVault OTX
- Weighted confidence scoring with provider reliability factors
- Redis caching with per-IoC-type TTLs (IP: 1h, hash: 24h, URL: 30m)
- Auto-detect IoC type (IPv4, IPv6, MD5, SHA1, SHA256, domain, URL, email)
- Bulk enrichment endpoint

**Detection Rule Generator**
- AI-generated Sigma rules from natural language threat descriptions
- Auto-conversion to YARA-L 2.0, KQL, SPL, and EQL
- Basic Sigma YAML validation
- MITRE technique and severity extraction from generated rules

**MITRE ATT&CK Mapper**
- AI-powered behavior-to-technique mapping
- Kill chain heatmap visualization across 14 Enterprise tactics
- Expandable technique cards with confidence scores and reasoning
- Full Enterprise ATT&CK tactic reference (TA0001-TA0043)

**Log Parser & Normalizer**
- Auto-detect format: CEF, LEEF, JSON, Syslog, XML/EVTX, CSV
- Normalized event schema (timestamp, source/dest IP, user, action, outcome)
- IoC extraction from raw log data (IPs, hashes, domains)
- Event timeline visualization
- Sample data loaders for quick testing

**Report Generator**
- AI-generated incident reports and executive summaries
- 4 templates: incident report, executive summary, purple team, pentest
- Markdown section parsing with collapsible sections
- Copy-to-clipboard for markdown export

**Playbook Builder**
- AI-generated IR playbooks with structured phases
- 5 categories: phishing, malware, credential leak, ransomware, insider threat
- Escalation matrix with N1/N2/N3 role assignments
- Markdown rendering with copy support

**Severity Classifier**
- Weighted scoring engine (asset criticality, data sensitivity, time context, affected assets)
- Score-to-severity mapping (P1-P4) with SLA calculation
- Escalation path routing
- Interactive visual gauge and factor breakdown

**Dashboard**
- Live metrics from backend API (alerts, IoCs, rules, AI accuracy)
- AI provider status display (Ollama + Anthropic)
- Module grid with all 8 security modules
- Tech stack summary

**DevOps**
- Multi-stage Dockerfiles for optimized production images
- Production docker-compose override with Gunicorn + nginx
- Makefile with common development shortcuts
- .dockerignore files for both backend and frontend
- Automated setup script with health checks

### Testing
- 87 unit tests covering all modules
- IoC type detection, provider registry, log parsers (CEF, LEEF, JSON, Syslog, XML, CSV)
- Sigma validation, AI response JSON extraction, severity scoring engine
- Schema validation for triage workflows
