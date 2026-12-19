import os, sys, json, time, requests

UA = os.environ["SEC_USER_AGENT"]
H = {"User-Agent": UA}

def fetch(ticker, filing_date):
    idx = json.load(open("data/raw/filings_index.json"))
    meta = next((r for r in idx[ticker] if r["filing_date"] == filing_date), None)
    if not meta:
        sys.exit(f"No {ticker} 10-K filed {filing_date} in index")
    acc = meta["accession_number"]
    d = f"data/raw/{ticker}/{acc}"
    html_path = f"{d}/primary.html"
    os.makedirs(d, exist_ok=True)
    if os.path.exists(html_path) and os.path.getsize(html_path) > 100_000:
        print("cached:", html_path)
    else:
        r = requests.get(meta["source_url"], headers=H, timeout=60)
        r.raise_for_status()
        open(html_path, "wb").write(r.content)
        print("downloaded:", html_path)
        time.sleep(0.5)
    size = os.path.getsize(html_path)
    head = open(html_path, "rb").read(200000).decode("utf-8", "ignore")
    meta["html_path"] = html_path
    meta["html_bytes"] = size
    meta["looks_like_10k"] = "10-K" in head
    json.dump(meta, open(f"{d}/meta.json", "w"), indent=2)
    print(json.dumps(meta, indent=2))

if __name__ == "__main__":
    fetch(sys.argv[1], sys.argv[2])
