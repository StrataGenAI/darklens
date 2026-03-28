# DarkLens — AI-Powered Dark/Deep Web Research Agent

An ethical OSINT research platform combining AI-powered analysis with dark web crawling
capabilities for authorized security researchers and threat intelligence analysts.

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     Frontend (React + Vite)                     │
│           Chat UI · Dashboard · Threat Feed · D3 Graph          │
│                        :5173                                    │
└──────────────────────────┬──────────────────────────────────────┘
                           │ WebSocket + REST
┌──────────────────────────┴──────────────────────────────────────┐
│                    Backend (FastAPI + LangGraph)                 │
│                          :8000                                  │
│  ┌───────────┐  ┌──────────┐  ┌────────────┐  ┌─────────────┐  │
│  │ Orchestr. │  │ Crawler  │  │  Analysis  │  │   Parser    │  │
│  │ (LangGraph│  │ (Tor/    │  │ (Claude/   │  │ (trafilat/  │  │
│  │  Agent)   │  │  httpx)  │  │  RAG/NER)  │  │  spaCy/OCR) │  │
│  └─────┬─────┘  └────┬─────┘  └─────┬──────┘  └──────┬──────┘  │
│        │              │              │                │          │
│  ┌─────┴──────────────┴──────────────┴────────────────┴───────┐ │
│  │                    Storage Layer                            │ │
│  │  PostgreSQL · Elasticsearch · Pinecone · Redis             │ │
│  └────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
     │              │                │              │
┌────┴────┐  ┌──────┴─────┐  ┌──────┴──────┐  ┌───┴────┐
│Postgres │  │Elasticsearch│  │   Redis     │  │ Celery │
│  :5432  │  │   :9200     │  │   :6379     │  │ Worker │
└─────────┘  └────────────┘  └─────────────┘  └────────┘
```

## Prerequisites

- **Docker** and **Docker Compose** v2+
- **Python 3.11+** (for local development)
- **Node.js 20+** (for frontend development)
- **Tor daemon** running with SOCKS5 proxy on port 9050 and ControlPort 9051

## Quick Start

```bash
# 1. Clone and enter the project
cd darklens

# 2. Copy environment file and add your API keys
cp .env.example .env

# 3. Start all services
docker compose up -d

# 4. Open the frontend
open http://localhost:5173

# 5. Monitor Celery workers (optional)
open http://localhost:5555
```

## Environment Variables

| Variable | Description | Default |
|---|---|---|
| `ANTHROPIC_API_KEY` | Anthropic API key (required) | — |
| `PINECONE_API_KEY` | Pinecone API key (required for vector search) | — |
| `PINECONE_INDEX` | Pinecone index name | `darklens` |
| `DATABASE_URL` | PostgreSQL connection string | `postgresql+asyncpg://darklens:darklens@postgres:5432/darklens` |
| `REDIS_URL` | Redis connection string | `redis://redis:6379/0` |
| `ELASTICSEARCH_URL` | Elasticsearch URL | `http://elasticsearch:9200` |
| `TOR_PROXY` | Tor SOCKS5 proxy URL | `socks5h://127.0.0.1:9050` |
| `TOR_CONTROL_PORT` | Tor control port | `9051` |
| `TOR_CONTROL_PASSWORD` | Tor control password | — |
| `AWS_S3_BUCKET` | S3 bucket for raw content storage | `darklens-raw` |
| `ALLOWED_ORIGINS` | CORS allowed origins (comma-separated) | `http://localhost:5173` |
| `MAX_CRAWL_DEPTH` | Maximum crawl depth | `3` |
| `RATE_LIMIT_RPM` | API rate limit per minute | `10` |
| `JWT_SECRET` | JWT signing secret | `change-me-in-production` |
| `DEBUG` | Enable debug mode | `true` |

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| WebSocket | `/ws/chat/{session_id}` | Real-time chat with AI agent |
| GET | `/health` | Health check |
| GET | `/api/conversations` | List conversations |
| POST | `/api/crawl` | Create crawl job |
| GET | `/api/crawl` | List crawl jobs |
| GET | `/api/crawl/{id}` | Get crawl job status |
| DELETE | `/api/crawl/{id}` | Cancel crawl job |
| POST | `/api/search` | Semantic + keyword search |
| GET | `/api/search/suggest` | Search autocomplete |
| POST | `/api/reports/export` | Export report (JSON/PDF) |
| GET | `/api/reports/{id}` | Download report |

## Ethical Usage Policy

DarkLens is designed **exclusively** for authorized security research, threat intelligence,
and incident response activities. By using this tool, you agree to:

1. **Authorization**: Only investigate targets you have explicit legal authorization to research.
2. **Legal Compliance**: Comply with all applicable local, state, and federal laws.
3. **PII Handling**: Never store or distribute personally identifiable information (PII).
   DarkLens automatically detects and redacts PII before storage.
4. **Research Only**: Use findings for defensive security purposes — threat detection,
   vulnerability awareness, and incident response.
5. **No Harm**: Never use intelligence gathered to facilitate attacks, harassment, or
   any malicious activity.
6. **Responsible Disclosure**: Report discovered vulnerabilities through proper channels.

**Misuse of this tool for illegal activities is strictly prohibited.**

## Manual Setup Required

- **Tor Daemon**: Install and configure Tor with SOCKS5 proxy (port 9050) and ControlPort (9051)
- **Pinecone**: Create a vector index with 384 dimensions (for `all-MiniLM-L6-v2` embeddings)
- **spaCy Model**: Auto-installed in Docker, or run `python -m spacy download en_core_web_sm`
- **Playwright**: Auto-installed in Docker, or run `playwright install chromium`
