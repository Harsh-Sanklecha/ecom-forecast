# app/vector_store.py
from typing import List, Dict, Any
import chromadb
from chromadb.config import Settings
import os
import uuid

# Provide an embedding function wrapper. For Gemini, you'll wrap an HTTP call to embeddings endpoint.
# Here we expect a function embed_texts(List[str]) -> List[List[float]]
class ChromaClient:
    def __init__(self, chroma_dir: str = "./chroma_db", collection_name: str = "ecom_kg"):
        self.client = chromadb.Client(Settings(chroma_db_impl="duckdb+parquet", persist_directory=chroma_dir))
        self.collection = self.client.get_or_create_collection(name=collection_name)

    def upsert_nodes(self, items: List[Dict[str,Any]], embed_fn):
        """
        items: list of dicts with at least 'id' and 'text' and 'metadata'
        """
        texts = [it["text"] for it in items]
        ids = [it["id"] for it in items]
        metadatas = [it.get("metadata",{}) for it in items]
        embeddings = embed_fn(texts)
        self.collection.upsert(ids=ids, metadatas=metadatas, documents=texts, embeddings=embeddings)

    def query_by_text(self, q:str, embed_fn, n:int=5, metadata_filter:Dict=None):
        emb = embed_fn([q])[0]
        results = self.collection.query(query_embeddings=[emb], n_results=n, where=metadata_filter or {})
        return results

    def persist(self):
        self.client.persist()
