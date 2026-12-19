import json, sys
sys.path.insert(0, ".")
from src.ingestion.fetch_filing import fetch
from src.parsing.parse_filing import parse
idx = json.load(open("data/raw/filings_index.json"))
for t, rows in idx.items():
    for r in rows:
        print("=" * 20, t, r["filing_date"])
        fetch(t, r["filing_date"])
        parse(t, r["accession_number"])
