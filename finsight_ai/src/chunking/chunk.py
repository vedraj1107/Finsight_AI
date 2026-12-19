import os, sys, json, glob

MAX_TOK = int(os.environ.get("CHUNK_MAX", 800))
OVERLAP = int(os.environ.get("CHUNK_OVERLAP", 100))
MIN_CHARS = 40

def tok(s):
    return int(len(s.split()) * 1.33)

def blocks(text):
    out, buf, in_tbl = [], [], False
    for ln in text.split("\n"):
        if ln.startswith("[TABLE_START"):
            in_tbl, buf = True, [ln]
        elif in_tbl:
            buf.append(ln)
            if ln.startswith("[TABLE_END"):
                out.append(("\n".join(buf), True)); in_tbl, buf = False, []
        else:
            out.append((ln, False))
    if buf:
        out.append(("\n".join(buf), True))
    return out

def split_big(b, is_tbl):
    lines = b.split("\n")
    head = lines[0] if is_tbl else None
    pieces, cur, ct = [], [], 0
    for ln in lines:
        t = tok(ln)
        if t > MAX_TOK:
            if cur:
                pieces.append("\n".join(cur)); cur, ct = [], 0
            w = ln.split(); step = int(MAX_TOK / 1.33)
            for k in range(0, len(w), step):
                pieces.append(" ".join(w[k:k + step]))
            continue
        if ct + t > MAX_TOK and cur:
            pieces.append("\n".join(cur))
            cur = [head] if head else []
            ct = tok(head) if head else 0
        cur.append(ln); ct += t
    if cur:
        pieces.append("\n".join(cur))
    return [(p, is_tbl) for p in pieces]

def chunk_section(text):
    units = []
    for b, tb in blocks(text):
        units += [(b, tb)] if tok(b) <= MAX_TOK else split_big(b, tb)
    chunks, cur, ct = [], [], 0
    for u in units:
        t = tok(u[0])
        if cur and ct + t > MAX_TOK:
            chunks.append(cur)
            keep, kt = [], 0
            for x in reversed(cur):
                if kt + tok(x[0]) > OVERLAP:
                    break
                keep.insert(0, x); kt += tok(x[0])
            cur, ct = keep, kt
        cur.append(u); ct += t
    if cur:
        chunks.append(cur)
    return chunks

def main():
    allc, ids = [], set()
    for f in sorted(glob.glob("data/processed/*/*/sections.json")):
        d = json.load(open(f, encoding="utf-8"))
        m = d["meta"]
        date = m["filing_date"].replace("-", "")
        n = 0
        for s in d["sections"]:
            if s["chars"] < MIN_CHARS:
                continue
            for i, ch in enumerate(chunk_section(s["text"])):
                text = "\n".join(u[0] for u in ch).strip()
                if not text:
                    continue
                cid = f"{m['ticker']}_10K_{date}_{s['section']}_{i:03d}"
                assert cid not in ids, f"duplicate id {cid}"
                ids.add(cid)
                allc.append({"chunk_id": cid, "text": text, "ticker": m["ticker"],
                             "company": m["company"], "form": m["form"],
                             "filing_date": m["filing_date"],
                             "accession_number": m["accession_number"],
                             "source_url": m["source_url"], "section": s["section"],
                             "section_title": s["title"], "chunk_index": i,
                             "has_table": any(u[1] for u in ch), "token_est": tok(text)})
                n += 1
        print(m["ticker"], m["filing_date"], "chunks:", n)
    with open("data/processed/chunks.jsonl", "w", encoding="utf-8") as fo:
        for c in allc:
            fo.write(json.dumps(c, ensure_ascii=False) + "\n")
    t = [c["token_est"] for c in allc]
    print("TOTAL", len(allc), "min/avg/max tok:", min(t), sum(t) // len(t), max(t),
          "table chunks:", sum(c["has_table"] for c in allc))
    print("sample id:", allc[len(allc) // 2]["chunk_id"])

if __name__ == "__main__":
    main()
