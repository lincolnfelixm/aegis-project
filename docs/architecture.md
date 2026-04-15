# Architecture

## System Overview

SOC AI Toolkit is structured as a modular monolith with clear separation between the API layer, business logic, AI providers, and data storage. Each security module operates independently, communicating through well-defined service interfaces.

## High-Level Architecture

```mermaid
graph TB
    subgraph Frontend["Frontend (React + TypeScript)"]
        UI[Dashboard / Triage / IoC / Rules]
    end

    subgraph Backend["Backend (FastAPI)"]
        API[REST API + Auth + Middleware]
        subgraph Modules["Security Modules"]
            TR[Alert Triage]
            IOC[IoC Enrichment]
            RG[Rule Generator]
            MIT[MITRE Mapper]
            LP[Log Parser]
            REP[Report Generator]
            PB[Playbook Builder]
            SC[Severity Classifier]
        end
        subgraph AI["AI Layer"]
            Router[AI Router]
            OL[Ollama Provider]
            AN[Anthropic Provider]
        end
    end

    subgraph OSINT["OSINT Sources"]
        VT[VirusTotal]
        AB[AbuseIPDB]
        SH[Shodan InternetDB]
        UH[URLhaus / MalwareBazaar]
        GN[GreyNoise]
        IP[IPinfo]
        OTX[AlienVault OTX]
    end

    subgraph Data["Data Layer"]
        PG[(PostgreSQL)]
        RD[(Redis)]
        MN[(MinIO)]
    end

    UI -->|REST| API
    API --> Modules
    TR --> Router
    RG --> Router
    MIT --> Router
    REP --> Router
    PB --> Router
    Router -->|simple tasks| OL
    Router -->|complex tasks| AN
    Router -.->|fallback| OL
    IOC -->|parallel async| VT & AB & SH & UH & GN & IP & OTX
    Modules --> PG
    IOC --> RD
    REP --> MN
```

## AI Routing Strategy

The AI Router decides which provider to use based on task complexity:

```mermaid
flowchart TD
    A[Incoming AI Task] --> B{Routing Strategy?}

    B -->|cloud_only| C[Anthropic Claude]
    B -->|local_only| D[Ollama Local]
    B -->|local_first| E{Task Type?}

    E -->|Simple: classify, extract, map| F{Ollama Available?}
    E -->|Complex: triage, generate, report| G{Anthropic Key Set?}

    F -->|Yes| D
    F -->|No| C

    G -->|Yes| C
    G -->|No| F
```

**Simple tasks** (severity classification, IoC extraction, MITRE mapping) run locally on Ollama to minimize latency and cost. **Complex tasks** (full triage analysis, rule generation, report writing) route to Anthropic Claude for higher quality output. If either provider is unavailable, the router falls back to the other.

## IoC Enrichment Pipeline

```mermaid
sequenceDiagram
    participant User
    participant API
    participant Service as IoC Service
    participant Cache as Redis Cache
    participant P1 as VirusTotal
    participant P2 as AbuseIPDB
    participant P3 as Shodan
    participant Pn as ...other providers

    User->>API: POST /api/v1/ioc/enrich
    API->>Service: enrich(value)
    Service->>Service: detect_ioc_type(value)
    Service->>Cache: cache_get(key)

    alt Cache Hit
        Cache-->>Service: cached result
        Service-->>API: IoCResponse
    else Cache Miss
        Service->>P1: query(type, value)
        Service->>P2: query(type, value)
        Service->>P3: query(type, value)
        Service->>Pn: query(type, value)
        Note over P1,Pn: All queries run in parallel (asyncio.gather)
        P1-->>Service: SourceResult
        P2-->>Service: SourceResult
        P3-->>Service: SourceResult
        Pn-->>Service: SourceResult
        Service->>Service: calculate_confidence(weighted)
        Service->>Cache: cache_set(key, result, TTL)
        Service-->>API: IoCResponse
    end

    API-->>User: JSON response with all source results
```

## Data Model

```mermaid
erDiagram
    alerts ||--o{ triage_results : has
    alerts {
        uuid id PK
        jsonb raw_data
        varchar source
        varchar title
        timestamptz created_at
    }

    triage_results {
        uuid id PK
        uuid alert_id FK
        varchar ai_provider
        varchar model_used
        jsonb result
        varchar analyst_feedback
        timestamptz created_at
    }

    ioc_lookups {
        uuid id PK
        varchar indicator_type
        text indicator_value
        jsonb enrichment_data
        float confidence_score
        timestamptz cached_until
        timestamptz created_at
    }

    detection_rules {
        uuid id PK
        varchar title
        text description
        text sigma_yaml
        jsonb conversions
        text[] mitre_techniques
        varchar severity
        text[] tags
        int version
        timestamptz created_at
    }
```

## Module Dependency Map

```
Alert Triage
├── calls → AI Router (for analysis)
├── calls → IoC Enrichment (extract & enrich IoCs)
├── calls → Severity Classifier (score alert)
└── calls → MITRE Mapper (map techniques)

IoC Enrichment
├── queries → 7 OSINT providers (parallel)
└── uses → Redis (cache with per-type TTL)

Rule Generator
├── calls → AI Router (generate Sigma)
├── calls → AI Router (convert to KQL/SPL/EQL/YARA-L)
└── validates → Sigma syntax

Report Generator
├── calls → AI Router (generate content)
└── uses → Jinja2 templates (PDF/DOCX)
```

## Security Considerations

- **API Keys**: All OSINT API keys stored in `.env`, never committed to VCS
- **Auth**: JWT-based with role separation (analyst/admin). Dev mode allows unauthenticated access
- **Rate Limiting**: OSINT providers have per-source rate limits respected via Redis-backed caching
- **Data Masking**: Report generator masks internal IPs and usernames by default
- **Input Validation**: All endpoints use Pydantic schemas with strict typing
