# FinSight AI - Agent 1 (data + retrieval)
Setup: python -m venv .venv, activate, pip install -r requirements.txt, copy .env.example to .env and set SEC_USER_AGENT (name + real email).
Rebuild everything: bash scripts/rebuild_all.sh
Query: python -m src.retrieval.retrieve "your question" --ticker MSFT --k 5 [--mode vector|bm25|hybrid]
See HANDOFF.md for the interface, schema, baseline and limitations.
