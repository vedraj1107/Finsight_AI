#!/usr/bin/env bash
set -e
set -a; source .env; set +a
export HF_HUB_DISABLE_XET=1
[ -f data/raw/filings_index.json ] || python scripts/verify_sec.py
python scripts/run_all.py
python src/chunking/chunk.py
python -m src.retrieval.build_index
python -m src.evaluation.retrieval_eval
