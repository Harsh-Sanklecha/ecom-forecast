# Ecom Forecast — Ecommerce Forecasting Agent

A small toolkit that builds a revenue knowledge graph from an uploaded revenue Excel sheet, stores KG nodes in ChromaDB (with embeddings), and runs a 36-month ecommerce forecast using a simple customer / marketing model. The project exposes a FastAPI backend and a Streamlit UI for ingestion and running forecasts.

## Key features
- Ingest an Excel revenue build sheet and convert canonical columns into a lightweight Revenue Knowledge Graph (`app/kg_builder.py`).
- Persist KG nodes into a Chroma collection with embeddings (`app/vector_store.py`, `app/embeddings.py`).
- Orchestrate assumptions and run a 36-month forecast with simple churn / CAC / AOV dynamics (`app/agent_core.py`).
- FastAPI endpoints to ingest and request forecasts (`app/fastapi_app.py`).
- Streamlit UI to upload sheets and run forecasts locally (`app/streamlit_ui.py`).

## Files of interest
- `app/fastapi_app.py` — FastAPI server exposing:
	- `POST /ingest/excel/` — Upload an Excel file (sheet name default: "Revenue Build up") to build a KG and upsert nodes into Chroma.
	- `POST /forecast/` — Request a forecast. Provide `start_month` (YYYY-MM-DD) and optional `user_inputs` overrides.
- `app/streamlit_ui.py` — Minimal Streamlit front-end that uploads files to the FastAPI and runs forecasts.
- `app/kg_builder.py` — Builds a canonical RevenueKG (networkx) and example nodes / edges from an Excel sheet.
- `app/vector_store.py` — Small wrapper around ChromaDB for upserting nodes and querying by embeddings.
- `app/embeddings.py` — Placeholder wrapper for embedding provider (expects a Gemini-like HTTP embeddings endpoint). Update `GEMINI_EMBED_URL` and `GEMINI_KEY` accordingly.
- `app/agent_core.py` — Forecasting logic (`run_36_month_forecast`) and an orchestration helper (`agent_prepare_assumptions`) that merges KG metadata with user overrides.

## Requirements
Dependencies are listed in `requirements.txt`.

Install them with:

```bash
python -m pip install -r requirements.txt
```

Use a virtual environment (venv or conda) for isolation.

## Environment
The repo expects a few environment configuration values for embeddings and Chroma. Create a `.env` file or export them in your shell:

```
GEMINI_KEY=your_gemini_api_key
GEMINI_EMBED_URL=https://your-gemini-endpoint/v1/embeddings
CHROMA_DIR=./chroma_storage
```

Notes:
- `app/embeddings.py` currently calls a placeholder `GEMINI_EMBED_URL`. Replace it with your real embeddings endpoint and authentication.
- `app/vector_store.py` uses a Chroma directory (default `./chroma_db`), change as desired when instantiating `ChromaClient`.

## Running locally (development)

1. Start the FastAPI server (serves ingestion and forecast endpoints):

```bash
# from project root
uvicorn app.fastapi_app:app --reload --host 0.0.0.0 --port 8000
```

2. (Optional) Open the Streamlit UI in a separate terminal to upload and run forecasts:

```bash
streamlit run app/streamlit_ui.py --server.port 8501
```

3. Use the Streamlit UI or call the FastAPI endpoints directly.

Endpoints summary
- POST /ingest/excel/?sheet_name=Revenue%20Build%20up — multipart file upload (field `file`). The ingestion will:
	- parse the provided sheet, create canonical KG nodes, and upsert documents into the Chroma collection using the embedding function from `app/embeddings.py`.
- POST /forecast/ — JSON body matching `ForecastRequest` expects:
	- `start_month` (string, YYYY-MM-DD)
	- `user_inputs` (optional dict of overrides)
	- `top_k` (optional int, how many KG nodes to retrieve)

Example payload for `/forecast/`:

```json
{
	"start_month": "2025-11-01",
	"user_inputs": {"starting_cac": 200, "start_total_customers": 1000}
}
```

If required inputs are missing, the API returns `{"status":"needs_inputs","missing":[...], ...}` so the caller can provide the missing values.

## Implementation notes & caveats
- Embeddings: `app/embeddings.py` demonstrates how to call an HTTP embeddings endpoint; it is intentionally generic. You must provide your own endpoint and key (environment variables) or swap it for your chosen embedding client.
- Chroma: `app/vector_store.py` uses ChromaDB with DuckDB+Parquet persistence. The collection stores documents, metadatas and embeddings.
- KG builder: `app/kg_builder.py` constructs a canonical set of nodes (MarketingExpense, CAC, NewCustomers, TotalCustomers, AverageOrder, AOV, GMV) and attaches simple metadata plus example values when detected in the sheet.
- Forecast model: `app/agent_core.py` implements a straightforward month-by-month simulation with churn, new customers as marketing / CAC and simple multiplicative GMV calculation. This is intentionally small and extensible.

## Development
- Add tests around `app/agent_core.py` (forecast correctness) and `app/kg_builder.py` (sheet parsing). Small unit tests would make it safer to iterate on the model.
- Consider swapping `app/embeddings.py` to a concrete provider SDK if you have one available. Do not commit API keys.

## Docker
This repository contains a `Dockerfile` placeholder. If you want a containerized run, add build steps that install Python deps and set environment variables. Example pattern:

1. Build: `docker build -t ecom-forecast .`
2. Run: `docker run --env-file .env -p 8000:8000 ecom-forecast`
---

