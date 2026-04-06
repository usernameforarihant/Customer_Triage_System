# Customer Triage

Agentic customer-support triage: classify, prioritize, extract entities, route, and draft a RAG-grounded reply. FastAPI + LangGraph + Postgres (pgvector) + optional Redis cache, with a small React operator UI.

## Quickstart (local)

1. **Start dependencies**

```bash
docker compose -f infra/docker/docker-compose.yml up -d
```

2. **Configure env**

Copy `.env.example` to `.env`. Set `DATABASE_URL` to your local Postgres (async URL):

`postgresql+asyncpg://triage:triage@localhost:5432/triage`

3. **Install Python deps**

```bash
python -m venv .venv
.\.venv\Scripts\activate   # Windows
pip install -e ".[dev]"
```

4. **Migrate**

```bash
set DATABASE_URL=postgresql+asyncpg://triage:triage@localhost:5432/triage
cd apps/api
alembic upgrade head
cd ../..
```

5. **Seed knowledge base (needs `OPENAI_API_KEY`)**

```bash
python scripts/seed_kb.py
```

6. **Run API**

```bash
uvicorn triage.main:app --reload --app-dir apps/api/src
```

7. **Run UI**

```bash
cd apps/web
npm install
npm run dev
```

Set `VITE_API_KEY` to match `API_KEYS` in `.env`. The Vite dev server proxies `/v1` to `http://localhost:8000`.

## API

- `POST /v1/tickets` — create ticket (`X-API-Key` required)
- `POST /v1/tickets/{id}/triage` — run LangGraph pipeline
- `GET /v1/tickets/{id}` — ticket + latest triage + events
- `GET /v1/tickets` — list
- `POST /v1/search` — RAG debug search
- `POST /v1/feedback` — operator feedback
- `GET /healthz`, `GET /readyz`

## Offline evaluation

```bash
set TRIAGE_USE_LLM=false
python -m packages.evals.runners.run_offline --limit 200
```

Report: `packages/evals/reports/latest.json`.

## Deploy (Render)

See [infra/render/render.yaml](infra/render/render.yaml). Set `DATABASE_URL` for the web service to an **async** URL (`postgresql+asyncpg://...`) using the same host/user/password/database as the Render Postgres instance (the default `postgresql://` string from the dashboard must be converted). The UI static site needs `VITE_API_BASE` pointing at the public API URL and `VITE_API_KEY` matching `API_KEYS`.

## Tests

```bash
pytest apps/api/tests
```
