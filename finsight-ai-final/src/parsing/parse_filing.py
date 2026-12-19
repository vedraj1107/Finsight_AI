import warnings; warnings.filterwarnings('ignore')
import os, sys, re, json
from bs4 import BeautifulSoup, NavigableString

BLOCKS = ["p", "div", "br", "li", "h1", "h2", "h3", "h4", "h5", "h6", "tr"]
ITEM_RE = re.compile(r"^ITEM\s+(\d{1,2}[ABC]?)\s*\.\s*(.*)$", re.I)

def table_to_text(tbl, tid):
    rows = []
    for tr in tbl.find_all("tr"):
        cells = [re.sub(r"\s+", " ", c.get_text(" ", strip=True).replace("\xa0", " ")).strip()
                 for c in tr.find_all(["td", "th"])]
        cells = [c for c in cells if c and c not in ("$", ")", "%")]
        if cells:
            rows.append(" | ".join(cells))
    if not rows:
        return None
    return f"\n[TABLE_START id={tid}]\n" + "\n".join(rows) + f"\n[TABLE_END id={tid}]\n"

def parse(ticker, acc):
    d = f"data/raw/{ticker}/{acc}"
    meta = json.load(open(f"{d}/meta.json"))
    html = open(f"{d}/primary.html", "rb").read().decode("utf-8", "ignore")
    soup = BeautifulSoup(html, "lxml")
    for h in soup.find_all("ix:header"):
        h.decompose()
    for i, tbl in enumerate(soup.find_all("table"), 1):
        txt = table_to_text(tbl, f"T{i:04d}")
        if txt:
            tbl.replace_with(NavigableString(txt))
        else:
            tbl.decompose()
    for br in soup.find_all("br"):
        br.replace_with("\n")
    for t in soup.find_all(BLOCKS):
        t.append("\n")
    text = soup.get_text("")
    lines = []
    for ln in text.split("\n"):
        ln = re.sub(r"\s+", " ", ln.replace("\xa0", " ")).strip()
        if not ln or re.fullmatch(r"\d{1,3}", ln) or ln.lower() == "table of contents":
            continue
        lines.append(ln)

    cands = []
    for i, ln in enumerate(lines):
        m = ITEM_RE.match(ln)
        if m and len(ln) < 250 and "[TABLE" not in ln and " | " not in ln:
            cands.append((i, m.group(1).upper(), m.group(2).strip() or lines[i+1][:80]))
    best = {}
    for k, (i, key, title) in enumerate(cands):
        end = cands[k + 1][0] if k + 1 < len(cands) else len(lines)
        size = sum(len(x) for x in lines[i:end])
        if key not in best or size > best[key][0]:
            best[key] = (size, i, title)
    starts = sorted((v[1], k, v[2]) for k, v in best.items())
    sections = []
    if starts and starts[0][0] > 0:
        sections.append(("FRONT", "Cover / front matter", 0, starts[0][0]))
    for n, (i, key, title) in enumerate(starts):
        end = starts[n + 1][0] if n + 1 < len(starts) else len(lines)
        sections.append((f"ITEM{key}", title, i, end))

    out = {"meta": meta, "sections": []}
    for sec, title, s, e in sections:
        body = "\n".join(lines[s:e])
        out["sections"].append({"section": sec, "title": title, "start_line": s, "end_line": e,
                                "chars": len(body), "tables": body.count("[TABLE_START"), "text": body})
    od = f"data/processed/{ticker}/{acc}"
    os.makedirs(od, exist_ok=True)
    open(f"{od}/clean.txt", "w", encoding="utf-8").write("\n".join(lines))
    json.dump(out, open(f"{od}/sections.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print(f"total lines: {len(lines)}  tables: {text.count('[TABLE_START')}")
    for s in out["sections"]:
        print(f"{s['section']:10} chars={s['chars']:>8} tables={s['tables']:>3}  {s['title'][:50]}")

if __name__ == "__main__":
    parse(sys.argv[1], sys.argv[2])
