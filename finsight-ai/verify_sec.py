import os, json, time, requests

UA = os.environ["SEC_USER_AGENT"]
H = {"User-Agent": UA}
COMPANIES = {"MSFT": "0000789019", "AAPL": "0000320193"}

out = {}
for t, cik in COMPANIES.items():
    r = requests.get(f"https://data.sec.gov/submissions/CIK{cik}.json", headers=H, timeout=30)
    r.raise_for_status()
    j = r.json()
    rec = j["filings"]["recent"]
    rows = []
    for i, form in enumerate(rec["form"]):
        if form == "10-K":
            acc = rec["accessionNumber"][i]
            doc = rec["primaryDocument"][i]
            url = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc.replace('-','')}/{doc}"
            rows.append({"ticker": t, "company": j["name"], "cik": cik, "form": form,
                         "filing_date": rec["filingDate"][i], "report_date": rec["reportDate"][i],
                         "accession_number": acc, "primary_doc": doc, "source_url": url})
    out[t] = rows[:3]
    print(t, j["name"], len(rows), "10-Ks found")
    time.sleep(0.5)

for t, rows in out.items():
    for row in rows:
        h = requests.get(row["source_url"], headers=H, timeout=30)
        row["http_status"] = h.status_code
        print(t, row["filing_date"], row["accession_number"], h.status_code)
        time.sleep(0.5)

os.makedirs("data/raw", exist_ok=True)
json.dump(out, open("data/raw/filings_index.json", "w"), indent=2)
print("saved data/raw/filings_index.json")
