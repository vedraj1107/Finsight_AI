import json, re, argparse
from dataclasses import dataclass, asdict
from functools import lru_cache
from typing import Optional
import numpy as np

K_RRF = 60
CAND = 15
QPREFIX = "Represent this sentence for searching relevant passages: "

@dataclass
class RetrievedChunk:
    chunk_id: str
    text: str
    source_url: str
    ticker: str
    company: str
    form: str
    filing_date: str
    accession_number: str
    section: str
    section_title: str
    chunk_index: int
    has_table: bool
    vector_rank: Optional[int]
    bm25_rank: Optional[int]
    vector_score: Optional[float]
    bm25_score: Optional[float]
    fused_rank: int
    fused_score: float  # hybrid = RRF score; vector/bm25 mode = that mode's raw score

def _tok(s):
    return re.findall(r"[a-z0-9]+", s.lower())

def _doc_text(c):
    return f"{c['company']} {c['form']} {c['filing_date']} {c['section_title']}\n{c['text']}"

@lru_cache(maxsize=1)
def _load():
    import faiss
    from sentence_transformers import SentenceTransformer
    from rank_bm25 import BM25Okapi
    meta = json.load(open("data/index/index_meta.json"))
    chunks = [json.loads(l) for l in open("data/processed/chunks.jsonl", encoding="utf-8")]
    assert [c["chunk_id"] for c in chunks] == meta["chunk_ids"], "index stale: rebuild index"
    index = faiss.read_index("data/index/faiss.index")
    model = SentenceTransformer(meta["model"])
    model.max_seq_length = 512
    bm25 = BM25Okapi([_tok(_doc_text(c)) for c in chunks])
    return chunks, index, model, bm25

def _top(scores, allowed, n, floor=None):
    order = np.argsort(-scores)
    out = [int(i) for i in order if allowed[i] and (floor is None or scores[i] > floor)]
    return out[:n]

def retrieve(query: str, ticker: Optional[str] = None, form: Optional[str] = None,
             top_k: int = 8, mode: str = "hybrid") -> list:
    chunks, index, model, bm25 = _load()
    N = len(chunks)
    allowed = np.array([(ticker is None or c["ticker"] == ticker.upper()) and
                        (form is None or c["form"] == form) for c in chunks])
    q = model.encode([QPREFIX + query], normalize_embeddings=True).astype("float32")
    D, I = index.search(q, N)
    vscore = np.full(N, -1e9, dtype="float32")
    vscore[I[0]] = D[0]
    bscore = np.array(bm25.get_scores(_tok(query)))

    vtop = _top(vscore, allowed, CAND)
    btop = _top(bscore, allowed, CAND, floor=0)
    vr = {i: r for r, i in enumerate(vtop, 1)}
    br = {i: r for r, i in enumerate(btop, 1)}

    if mode == "vector":
        final = [(i, float(vscore[i])) for i in _top(vscore, allowed, top_k)]
    elif mode == "bm25":
        final = [(i, float(bscore[i])) for i in _top(bscore, allowed, top_k, floor=0)]
    else:
        fused = {}
        for i in set(vr) | set(br):
            fused[i] = (1 / (K_RRF + vr[i]) if i in vr else 0) + (1 / (K_RRF + br[i]) if i in br else 0)
        final = sorted(fused.items(), key=lambda x: (-x[1], vr.get(x[0], 99)))[:top_k]

    res = []
    for rank, (i, sc) in enumerate(final, 1):
        c = chunks[i]
        res.append(RetrievedChunk(
            chunk_id=c["chunk_id"], text=c["text"], source_url=c["source_url"],
            ticker=c["ticker"], company=c["company"], form=c["form"],
            filing_date=c["filing_date"], accession_number=c["accession_number"],
            section=c["section"], section_title=c["section_title"],
            chunk_index=c["chunk_index"], has_table=c["has_table"],
            vector_rank=vr.get(i), bm25_rank=br.get(i),
            vector_score=float(vscore[i]), bm25_score=float(bscore[i]),
            fused_rank=rank, fused_score=float(sc)))
    return res

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("query")
    ap.add_argument("--ticker"); ap.add_argument("--form")
    ap.add_argument("--k", type=int, default=8)
    ap.add_argument("--mode", default="hybrid", choices=["hybrid", "vector", "bm25"])
    ap.add_argument("--out", help="write full JSON to this path")
    a = ap.parse_args()
    r = retrieve(a.query, a.ticker, a.form, a.k, a.mode)
    for c in r:
        print(f"{c.fused_rank}. {c.chunk_id} v={c.vector_rank} b={c.bm25_rank} s={c.fused_score:.4f} | {c.text[:100]!r}")
    if a.out:
        json.dump([asdict(c) for c in r], open(a.out, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
        print("saved", a.out)
