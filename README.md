# Monday.com Business Intelligence Agent

Production-style conversational BI agent for founders and executives.
It reads data from monday.com boards (Deals + Work Orders) through a monday MCP server, normalizes messy real-world records, persists chat interactions in MongoDB, and returns insight-oriented answers with data caveats.

## Architecture

- `app/main.py`: FastAPI API app (backend only).
- `app/services/monday/*`: monday MCP integration and board repository.
- `app/services/normalization/cleaners.py`: resilient parsing and data quality handling.
- `app/services/analytics/metrics_service.py`: cross-board metrics computation.
- `app/services/query/nlu_service.py`: intent extraction and lightweight query understanding.
- `app/services/chat/bi_agent.py`: orchestration and response generation.
- `app/services/leadership/briefing_service.py`: leadership update summarization.
- `app/services/persistence/chat_history_repository.py`: MongoDB chat persistence.
- `frontend/`: separate React + Vite client app.

## Setup

1. Create monday boards and import both CSV files in the `data` folder:
   - Deals board
   - Work Orders board
2. Configure board column types in monday (status/date/number/text recommended).
3. Copy env template:
   - `cp .env.example .env`
4. Fill required values:
   - `MONDAY_INTEGRATION_MODE` (`api` recommended)
   - `MONDAY_MCP_AUTH_TOKEN` (use your monday API token)
   - `MONDAY_API_URL` (default: `https://api.monday.com/v2`)
   - `MONDAY_MCP_URL` (only needed if using mode `mcp`)
   - `MONDAY_LIST_TOOL_NAME` (needed only in `mcp` mode)
   - `DEALS_BOARD_ID`
   - `WORK_ORDERS_BOARD_ID`
   - Optional for LLM narrative responses:
     - `OPENAI_API_KEY`
     - `LLM_MODEL`
   - `MONGODB_ATLAS_URL` (keep empty initially, paste Atlas URL later)

## Run backend locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Backend runs on [http://localhost:8000](http://localhost:8000)

## Run frontend locally (React + Vite)

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Frontend runs on [http://localhost:5173](http://localhost:5173)

## Deployment

Backend is Dockerized via `Dockerfile`. Works on Render/Fly.io/Railway/Azure Container Apps.

Example:

```bash
docker build -t monday-bi-agent .
docker run --env-file .env -p 8000:8000 monday-bi-agent
```

## Notes on Data Resilience

- Drops malformed duplicate-header rows.
- Converts mixed numeric strings (`"1,310.85"`, `"5360 HA"`, etc.).
- Handles `#VALUE!`, nulls, and malformed dates gracefully.
- Returns caveats and assumptions with each response.
- Persists query/response history in MongoDB when `MONGODB_ATLAS_URL` is configured.
- Uses robust key normalization to handle monday-imported column title drift.
- If `OPENAI_API_KEY` is set, responses use LLM narrative generation; otherwise deterministic fallback is used.

## Leadership Updates Interpretation

Implemented as a weekly executive brief containing:
- Pipeline health (open + weighted)
- Sector concentration
- Ongoing delivery load
- Receivables risk and action focus
