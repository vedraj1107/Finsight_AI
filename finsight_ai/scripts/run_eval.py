"""One-command evaluation. Usage:
  python scripts/run_eval.py --tag baseline [--judge] [--limit N] [--sleep 6] [--top-k 6]
Saves data/eval/agent2/results/<tag>_<timestamp>.json (metrics + per-question records)."""
import argparse, datetime, json, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from src.answering.llm import GeminiClient, load_env
from src.answering.generate import generate_answer
from src.answering.convert import to_chunks
from src.answering.prompt import PROMPT_VERSION
from src.evaluation.agent2_metrics import load_dataset, first_relevant_rank, aggregate
from src.evaluation.agent2_judge import judge


class Throttled:
    def __init__(self, llm, sleep): self.llm, self.sleep, self.model = llm, sleep, llm.model
    def complete(self, s, u):
        time.sleep(self.sleep)
        return self.llm.complete(s, u)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="baseline"); ap.add_argument("--judge", action="store_true")
    ap.add_argument("--limit", type=int); ap.add_argument("--sleep", type=float, default=12.0)
    ap.add_argument("--top-k", type=int, default=6); ap.add_argument("--no-cache", action="store_true")
    a = ap.parse_args()
    load_env()
    from src.retrieval.retrieve import retrieve  # Agent 1's function, imported only
    ds = load_dataset()
    qs = ds["questions"][: a.limit] if a.limit else ds["questions"]
    llm = Throttled(GeminiClient(), a.sleep)
    records = []
    consec_429 = 0
    for i, q in enumerate(qs, 1):
        chunks10 = to_chunks(retrieve(q["question"], ticker=q["ticker"], top_k=10))
        rec = {"question_id": q["question_id"], "category": q["category"],
               "expected_answerable": q["expected_answerable"],
               "first_relevant_rank": first_relevant_rank(chunks10, q) if q["expected_answerable"] else None,
               "retrieved_ids": [c.chunk_id for c in chunks10]}
        res = generate_answer(q["question"], chunks10[: a.top_k], llm, use_cache=not a.no_cache)
        v = res.validation
        rec.update(error=res.error, repair_used=res.repair_used,
                   fp_total=res.first_pass_total_citations or 0, fp_valid=res.first_pass_mech_valid or 0, abstained=res.answer.abstained, answer=res.answer.answer,
                   abstention_reason=res.answer.abstention_reason,
                   n_claims=len(v.claims), n_claims_cited_valid=sum(c.all_mechanically_valid for c in v.claims),
                   n_citations=v.total_citations, n_valid_id=v.valid_id_count,
                   n_quote_found=v.quote_found_count, n_mech_valid=v.mechanically_valid_count,
                   kp_total=len(q["expected_key_points"]), kp_covered=0, judged=False,
                   n_claims_supported=0, n_citations_supported=0,
                   claims=[c.model_dump() for c in res.answer.claims],
                   rejected_claims=[c.model_dump() for c in res.rejected_claims])
        if a.judge and not res.error and not res.answer.abstained:
            kept = res.answer.claims
            jc = [{"claim": c.claim_text, "quotes": [x.exact_quote for x in c.citations]} for c in kept]
            kps = q["expected_key_points"] if q["expected_answerable"] else []
            j = judge(llm, res.answer.answer, jc, kps)
            if j:
                rec.update(judged=True, n_claims_supported=sum(j["claims"]), kp_covered=sum(j["key_points"]),
                           n_citations_supported=sum(len(c.citations) for c, ok in zip(kept, j["claims"]) if ok))
        records.append(rec)
        streak = streak + 1 if rec["error"] else 0
        if streak >= 3:
            print("ABORT: 3 generation errors in a row (rate limit/quota?). Saving as INCOMPLETE."); 
        consec_429 = consec_429 + 1 if (res.error and "429" in res.error) else 0
        if consec_429 >= 3:
            print("\nSTOPPED: Gemini quota/rate limit (429) 3x in a row. Nothing saved. Wait (or switch "
                  "GEMINI_MODEL, e.g. gemini-flash-lite-latest) and rerun: answers already generated are cached.")
            sys.exit(2)
        print(f"[{i}/{len(qs)}] {q['question_id']} abstained={rec['abstained']} "
              f"rank={rec['first_relevant_rank']} citations={rec['n_mech_valid']}/{rec['n_citations']}"
              + (f" ERROR={rec['error']}" if rec["error"] else ""), flush=True)
        if streak >= 3:
            break

    out = {"meta": {"tag": a.tag, "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    "dataset_version": ds["dataset_version"], "n_questions_run": len(qs),
                    "prompt_version": PROMPT_VERSION, "model": llm.model, "gen_top_k": a.top_k,
                    "retrieval_top_k": 10, "judge": a.judge,
                    "complete_run": all(not r["error"] for r in records)},
           "metrics": aggregate(records), "records": records}
    d = pathlib.Path("data/eval/agent2/results"); d.mkdir(parents=True, exist_ok=True)
    incomplete = len(records) < len(qs) or out["metrics"]["n_generation_errors"] > 0
    out["meta"]["complete"] = not incomplete
    p = d / f"{'INCOMPLETE_' if incomplete else ''}{a.tag}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    p.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out["metrics"], indent=2)); print("saved:", p)
    if not out["meta"]["complete_run"]:
        print(f"WARNING: {out['metrics']['n_generation_errors']} generation errors. NOT a valid baseline; rerun.")


if __name__ == "__main__":
    main()
