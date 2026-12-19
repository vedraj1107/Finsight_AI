import json, datetime
from src.retrieval.retrieve import retrieve

KS = [1, 3, 5, 10]
chunks = [json.loads(l) for l in open("data/processed/chunks.jsonl", encoding="utf-8")]
labels = json.load(open("data/eval/retrieval_labels.json", encoding="utf-8"))
meta = json.load(open("data/index/index_meta.json"))

def resolve(l):
    return {c["chunk_id"] for c in chunks if c["ticker"] == l["ticker"]
            and c["section"] == l["section"]
            and all(s in c["text"].lower() for s in l["contains"])}

rels, unresolved = {}, []
for l in labels:
    r = resolve(l)
    (rels.__setitem__(l["id"], r) if r else unresolved.append(l["id"]))
used = [l for l in labels if l["id"] in rels]
print(f"questions: {len(labels)} | resolved: {len(used)} | unresolved: {unresolved}")

report = {"timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
          "dataset": "data/eval/retrieval_labels.json", "n_questions": len(used),
          "unresolved": unresolved, "n_chunks": len(chunks), "embed_model": meta["model"],
          "chunk_params": "800 tok max / 100 overlap", "modes": {}}
for mode in ["vector", "bm25", "hybrid"]:
    hits = {k: 0 for k in KS}; misses = []
    for l in used:
        ids = [c.chunk_id for c in retrieve(l["q"], l["ticker"], None, 10, mode)]
        for k in KS:
            if any(i in rels[l["id"]] for i in ids[:k]):
                hits[k] += 1
        if not any(i in rels[l["id"]] for i in ids[:5]):
            misses.append(l["id"])
    n = len(used)
    report["modes"][mode] = {f"recall@{k}": round(hits[k] / n, 3) for k in KS}
    report["modes"][mode]["missed@5"] = misses
    print(f"{mode:7}", "  ".join(f"R@{k}={hits[k]}/{n}={hits[k]/n:.2f}" for k in KS), "| missed@5:", misses)

json.dump(report, open("data/eval/retrieval_baseline.json", "w"), indent=2)
print("saved data/eval/retrieval_baseline.json")
