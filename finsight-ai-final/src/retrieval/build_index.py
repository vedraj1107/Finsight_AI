import json, os
import numpy as np, faiss
from sentence_transformers import SentenceTransformer

MODEL = os.environ.get("EMBED_MODEL", "BAAI/bge-small-en-v1.5")
os.makedirs("data/index", exist_ok=True)
chunks = [json.loads(l) for l in open("data/processed/chunks.jsonl", encoding="utf-8")]

def doc_text(c):
    return f"{c['company']} {c['form']} {c['filing_date']} {c['section_title']}\n{c['text']}"

m = SentenceTransformer(MODEL)
m.max_seq_length = 512
emb = m.encode([doc_text(c) for c in chunks], batch_size=16,
               normalize_embeddings=True, show_progress_bar=True).astype("float32")
idx = faiss.IndexFlatIP(emb.shape[1])
idx.add(emb)
faiss.write_index(idx, "data/index/faiss.index")
json.dump({"model": MODEL, "n": len(chunks), "chunk_ids": [c["chunk_id"] for c in chunks]},
          open("data/index/index_meta.json", "w"))
print("indexed", len(chunks), "chunks | dim", emb.shape[1], "| model", MODEL)
