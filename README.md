# FinSight AI

Evidence-backed research assistant for SEC 10-K filings (Apple, Microsoft): hybrid retrieval, answers only from retrieved
text, mechanically verified citations, abstention when evidence is missing, and a repeatable evaluation set.
Research tool only, **not investment advice**.

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate      # Windows Git Bash: source .venv/Scripts/activate
pip install -r requirements.txt
cp .env.example .env                                   # set SEC_USER_AGENT and GEMINI_API_KEY (never commit .env)
bash scripts/rebuild_all.sh                            # downloads filings from SEC and builds the indexes (data/processed, data/index are not in git)
python -m pytest tests/
streamlit run app/streamlit_app.py
```

Interface and retrieval details: see `HANDOFF.md`.

## Part 1: Data and retrieval (Agent 1)

Rebuild everything: `bash scripts/rebuild_all.sh`
Query: `python -m src.retrieval.retrieve "your question" --ticker MSFT --k 5 [--mode vector|bm25|hybrid]`
The retrieval baseline and known limitations are in `HANDOFF.md`.

## Part 2: Answering, Citations and Evaluation (Agent 2)

FinSight AI answers questions about public-company SEC 10-K filings (Apple, Microsoft) **only from retrieved filing text**,
shows verifiable citations, abstains when the filings do not contain the answer, and measures its own quality with a
repeatable test set. It is a research assistant, **not investment advice**.

## Architecture

```mermaid
flowchart LR
    Q[User question] --> R["retrieve()<br/>(Agent 1: hybrid BM25 + vector, RRF)"]
    R --> G["Answer generation<br/>(LLM adapter, strict JSON)"]
    G --> V["Deterministic citation validator<br/>(ID in retrieved set + exact normalised quote)"]
    V -->|some quotes fail| RP["One repair retry"]
    RP --> V
    V --> UI["Streamlit UI<br/>answer + evidence cards + abstention"]
    V --> EV["Evaluation runner<br/>retrieval, abstention, citation, LLM-judge metrics"]
    EV --> D["Dashboard: baseline vs current"]
```

Agent 1 owns ingestion, chunking and retrieval. Agent 2 only imports `retrieve()`.

## Layout

| Path | Purpose |
|---|---|
| `src/schemas.py` | Pydantic models (chunk, claim, citation, validation, result) |
| `src/citations/validator.py` | Deterministic validator, no LLM |
| `src/answering/` | Prompt (`PROMPT_VERSION`), provider adapter (Gemini), generation, repair retry, disk cache |
| `src/evaluation/agent2_metrics.py` | Metric functions (numerator/denominator for every ratio) |
| `src/evaluation/agent2_judge.py` | Optional LLM judge for semantic support |
| `data/eval/agent2/questions.json` | Fixed test set v1 (28 questions, 6 unanswerable) |
| `scripts/ask.py`, `scripts/run_eval.py` | CLI question and one-command evaluation |
| `app/streamlit_app.py` | Dashboard (Ask tab + Evaluation tab) |
| `tests/` | Unit tests; run without any LLM |

## Setup

```bash
pip install -r requirements.txt pydantic pytest streamlit
cp .env.example .env     # then set GEMINI_API_KEY and GEMINI_MODEL (never commit .env)
python -m pytest tests/
streamlit run app/streamlit_app.py
```

Ask one question from the CLI: `python scripts/ask.py "What are Apple's reportable segments?" --ticker AAPL`

## Rerun the evaluation (one command)

```bash
python scripts/run_eval.py --tag <name> --judge --sleep 15
```

Results are saved to `data/eval/agent2/results/<tag>_<timestamp>.json` with dataset version, prompt version, model and
timestamp. Always compare runs on the same dataset version. The Evaluation tab shows baseline vs current.
`--judge` is optional and uses extra LLM calls; the deterministic checks never need an LLM.

## How citations are checked

1. The model returns claims, each with `chunk_id` and `exact_quote`.
2. The validator rejects any `chunk_id` that was not in the retrieved set.
3. The quote must be an exact substring of that chunk after normalising whitespace, case, curly quotes and dashes.
4. A claim with any failed citation is rejected. If a claim fails, the model gets one repair retry (the failing quotes are
   shown to it); if it still fails, the claim is dropped and, if nothing is left, the system abstains.
5. Mechanical validity is **not** semantic support. A correct quote can still fail to support the claim, so semantic
   support is measured separately by an LLM judge.

## Metrics (formulas)

Every ratio is reported as numerator/denominator; a zero denominator is shown as undefined, never hidden.

| Metric | Definition |
|---|---|
| Retrieval hit@k | answerable questions with a labelled-relevant chunk in the top k / answerable questions |
| Quote validity | citations with valid ID and exact quote / all citations |
| Invalid-ID rate | citations whose ID was not retrieved / all citations |
| Coverage | claims with at least one mechanically valid citation / all claims (answerable questions) |
| Correct abstain | unanswerable questions where the system abstained / unanswerable questions |
| False abstain | answerable questions where the system abstained / answerable questions |
| Claim support (judge) | claims judged supported by their quotes / all claims (answerable questions) |
| Citation precision (judge) | citations of valid and judged-supported claims / all citations |
| Key-point recall (judge) | expected key points stated in the answer / all key points |

Retrieval labels: a chunk counts as relevant if the ticker matches, its section is in `relevant_sections`, and it contains
any of `relevant_keywords` (any filing year). This is a rough hand-made label, not exhaustive ground truth.

## Results (dataset v1, 28 questions: 22 answerable, 6 unanswerable)

Both runs had 0 generation errors and used `gemini-flash-lite-latest`. Baseline = prompt v1. v2 = prompt v1 + repair retry.

| Metric | Baseline (v1) | v2 |
|---|---|---|
| Retrieval hit@1 / @3 / @5 / @10 | 14/22, 18/22, 18/22, 20/22 | same (retrieval unchanged) |
| Correct abstain (unanswerable) | 6/6 | 6/6 |
| False abstain (answerable) | 3/22 | 2/22 |
| Quote validity | 65/70 (92.9%) | 77/77 (100%) |
| Invalid-ID rate | 0/70 | 0/77 |
| Coverage (answerable) | 48/51 (94.1%) | 58/58 (100%) |
| Claim support (LLM judge) | 47/50 (94.0%) | 45/57 (78.9%) |
| Citation precision (LLM judge) | 63/69 (91.3%) | 64/76 (84.2%) |
| Key-point recall (LLM judge) | 32/35 (91.4%) | 28/31 (90.3%) |
| Repair retry used | n/a | 2/28 questions |
| First-pass quote validity (before repair) | n/a | 82/85 (96.5%) |
| Ragas | Not run | Not run |

How to read this: the repair retry made every displayed quote match the filing text. Semantic support measured by the LLM
judge went down between runs and has **not** been explained. The judge is itself an LLM, varies between runs, and the
claim counts differ (50 vs 57), so do not conclude that v2 is better overall. Next step is to save the judge's per-claim
verdicts and inspect the failing claims.

## Limitations

- Only 10-K filings for Apple and Microsoft (FY2024 to FY2026 filings as ingested by Agent 1). No 10-Q, no other companies.
- Small test set (28 questions). Rates move a lot with one question; there are no confidence intervals.
- Retrieval labels use section and keyword matching, so Recall is a rough estimate. Retrieval hit@1 is 63.6%, which is
  the main cause of false abstentions (for example Q07 and Q13: the right chunk was not in the top results).
- Semantic metrics come from an LLM judge (same provider family as the generator), which can be wrong and is not
  deterministic. Ragas is not integrated, so no Ragas scores are claimed.
- No arithmetic: the system reports figures as written in the filing and does not calculate. Numeric tables are
  plain text chunks; there is no structured numeric extraction yet.
- Chunks overlap across fiscal years, so the same disclosure can appear in several filings; answers cite the filing year.
- No page numbers (HTML source). Citations give filing, section and the SEC URL.
- Questions that need ranking or opinion ("top products", "best segment") are abstained, since filings do not state them.
- Free-tier LLM quotas (HTTP 429) can interrupt long evaluation runs; use `--sleep` and small batches.
- Not investment advice. Do not use the output for trading decisions.
