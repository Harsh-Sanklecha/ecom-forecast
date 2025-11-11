# app/embeddings.py
import requests
import os

GEMINI_EMBED_URL = os.getenv("GEMINI_EMBED_URL", "https://gemini.example/v1/embeddings")  # placeholder

def gemini_embed_texts(texts: List[str]) -> List[List[float]]:
    # Example HTTP call — replace with real Gemini credentials/endpoint
    resp = requests.post(GEMINI_EMBED_URL, json={"texts": texts}, headers={"Authorization": f"Bearer {os.getenv('GEMINI_KEY')}"})
    resp.raise_for_status()
    return resp.json()["embeddings"]
