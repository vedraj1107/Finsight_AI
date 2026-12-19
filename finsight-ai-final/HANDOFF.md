# Agent 1 -> Agent 2 handoff

## Interface
```python
from src.retrieval.retrieve import retrieve, RetrievedChunk
retrieve(query: str, ticker: str | None = None, form: str | None = None,
         top_k: int = 8, mode: str = "hybrid") -> list[RetrievedChunk]
```
Run from the repo root (paths are relative). mode: "hybrid" (RRF, default) | "vector" | "bm25".

## RetrievedChunk fields
chunk_id, text (exact stored text), source_url, ticker, company, form, filing_date,
accession_number, section (e.g. ITEM1A), section_title, chunk_index, has_table,
vector_rank, bm25_rank (None if not in that retriever's top 15), vector_score, bm25_score,
fused_rank (1-based), fused_score (hybrid: RRF score; vector/bm25 mode: raw score).

## chunk_id format
{TICKER}_10K_{YYYYMMDD filing date}_{SECTION}_{index:03d}  e.g. MSFT_10K_20250730_ITEM1A_010
Stable as long as parsing and chunk settings (800 tok max / 100 overlap) do not change.
If you rebuild with different settings, IDs and labels change.

## Data
- 6 filings: MSFT (2024-07-30, 2025-07-30, 2026-07-29), AAPL (2024-11-01, 2025-10-31, 2026-11-03), all 10-K
- 595 chunks in data/processed/chunks.jsonl (229 contain tables)
- Page numbers are NOT available. Cite section + source_url only.
- Table chunks are text with [TABLE_START id=..] / [TABLE_END ..] markers, cells joined by " | ".

## Rebuild
bash scripts/rebuild_all.sh

## Sample output
data/sample_retrieval.json

## Baseline (data/eval/retrieval_baseline.json, 15 questions)
Recall@1/3/5/10 hit-rate: vector 0.87/0.93/1.00/1.00, bm25 0.60/0.67/0.73/0.73, hybrid 0.67/0.80/0.93/1.00.
Labels = ticker + section + keywords (any filing year). Small, hand-guessed set: rough baseline only.

## Known limitations
- Embedding model (bge-small, 512 token window) sees only the first ~512 tokens of an 800-token chunk.
- Chunks overlap across years, so the same disclosure appears once per filing year.
- Item 8 notes and exhibit lists are chunked as plain text/tables; no structured numeric extraction yet.
- 10-Q filings are not ingested.
