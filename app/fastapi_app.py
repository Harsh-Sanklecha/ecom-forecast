# app/fastapi_app.py
from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel
import shutil, os
from .kg_builder import build_from_revenue_sheet
from .vector_store import ChromaClient
from .embeddings import gemini_embed_texts
from .agent_core import agent_prepare_assumptions, run_36_month_forecast
import pandas as pd
import json

app = FastAPI()
chroma = ChromaClient(chroma_dir="./chroma_storage", collection_name="ecom_kg")

class ForecastRequest(BaseModel):
    start_month: str
    user_inputs: dict = {}
    top_k: int = 5

@app.post("/ingest/excel/")
async def ingest_excel(file: UploadFile = File(...), sheet_name: str = "Revenue Build up"):
    tmp_path = f"/tmp/{file.filename}"
    with open(tmp_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    kg = build_from_revenue_sheet(tmp_path, sheet_name=sheet_name)
    nodes = kg.nodes()
    items = []
    for n in nodes:
        nid = n["id"]
        text = f"{n['label']}: {n['description']}"
        meta = n.get("metadata",{})
        # include the formula if present
        items.append({"id": nid, "text": text, "metadata": meta})
    chroma.upsert_nodes(items, embed_fn=gemini_embed_texts)
    chroma.persist()
    return {"status":"ok", "ingested_nodes": len(items)}

@app.post("/forecast/")
def forecast(req: ForecastRequest):
    # Step 1: gather existing KG knowledge (simple text retrieval)
    # We query Chroma with a short query describing the business and needed keys
    query_text = "revenue drivers: MarketingExpense, CAC, NewCustomers, TotalCustomers, AverageOrder, AOV, churn rate, starting assumptions"
    res = chroma.query_by_text(query_text, embed_fn=gemini_embed_texts, n=req.top_k)
    # chroma returns dictionaries with 'documents', 'metadatas', 'ids' etc. Normalize:
    retrieved_docs = []
    if res and isinstance(res, dict):
        docs = res.get("documents", [[]])[0]
        metas = res.get("metadatas", [[]])[0]
        ids = res.get("ids", [[]])[0]
        for i,d in enumerate(docs):
            retrieved_docs.append({"id": ids[i] if i < len(ids) else str(i), "document": d, "metadata": metas[i] if i < len(metas) else {}})

    assumptions, missing, src = agent_prepare_assumptions(retrieved_docs, req.user_inputs)
    if missing:
        # Instead of asking interactively, we return the missing keys and let the caller supply them.
        return {"status":"needs_inputs","missing":missing,"assumptions_so_far":assumptions, "sources": src}

    df = run_36_month_forecast(req.start_month, assumptions)
    # return top-level KPIs and CSV
    csv = df.to_csv(index=False)
    return {"status":"ok", "forecast_csv": csv, "assumptions": assumptions}
