"""Pure metric functions (no LLM, no retrieval). Each ratio reports numerator/denominator."""
from __future__ import annotations
import json, pathlib

NOT_RUN = "Not run"
KS = (1, 3, 5, 10)


def load_dataset(path="data/eval/agent2/questions.json") -> dict:
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))


def ratio(num, den) -> dict:
    return {"num": num, "den": den, "value": (num / den) if den else None}


def is_relevant(chunk, q: dict) -> bool:
    """Label rule: ticker (if given) + section in relevant_sections + any keyword in text."""
    if q.get("ticker") and chunk.ticker != q["ticker"]:
        return False
    if q.get("relevant_chunk_ids"):
        return chunk.chunk_id in q["relevant_chunk_ids"]
    if q.get("relevant_sections") and chunk.section not in q["relevant_sections"]:
        return False
    kws = q.get("relevant_keywords") or []
    return (not kws) or any(k.lower() in chunk.text.lower() for k in kws)


def first_relevant_rank(chunks, q: dict):
    for i, c in enumerate(chunks, 1):
        if is_relevant(c, q):
            return i
    return None


def aggregate(records: list[dict]) -> dict:
    ans_all = [r for r in records if r["expected_answerable"]]
    ok = [r for r in records if not r.get("error")]
    ans = [r for r in ok if r["expected_answerable"]]
    un = [r for r in ok if not r["expected_answerable"]]
    m = {"n_questions": len(records), "n_answerable": len(ans_all),
         "n_unanswerable": len(records) - len(ans_all), "n_generation_errors": len(records) - len(ok)}

    m["retrieval_hit_rate_at_k"] = {
        f"@{k}": ratio(sum(1 for r in ans_all if r["first_relevant_rank"] and r["first_relevant_rank"] <= k),
                       len(ans_all)) for k in KS}
    m["abstention"] = {
        "correct_abstain_on_unanswerable": ratio(sum(r["abstained"] for r in un), len(un)),
        "false_abstain_on_answerable": ratio(sum(r["abstained"] for r in ans), len(ans)),
        "overall_correctness": ratio(sum(r["abstained"] == (not r["expected_answerable"]) for r in ok), len(ok)),
    }
    tot = sum(r["n_citations"] for r in ok)
    vid = sum(r["n_valid_id"] for r in ok)
    m["citations"] = {
        "mechanical_validity_rate": ratio(sum(r["n_mech_valid"] for r in ok), tot),
        "invalid_id_rate": ratio(tot - vid, tot),
        "quote_found_rate_among_valid_ids": ratio(sum(r["n_quote_found"] for r in ok), vid),
        "coverage_answerable": ratio(sum(r["n_claims_cited_valid"] for r in ans),
                                     sum(r["n_claims"] for r in ans)),
    }
    m["generation"] = {"repair_used": ratio(sum(bool(r.get("repair_used")) for r in ok), len(ok)),
                       "first_pass_quote_validity": ratio(sum(r.get("fp_valid", 0) for r in ok),
                                                          sum(r.get("fp_total", 0) for r in ok))}
    judged = [r for r in ok if r.get("judged")]
    if judged:
        jans = [r for r in judged if r["expected_answerable"]]
        m["semantic_llm_judge"] = {
            "claim_support_rate_answerable": ratio(sum(r["n_claims_supported"] for r in jans),
                                                   sum(r["n_claims"] for r in jans)),
            "citation_precision": ratio(sum(r["n_citations_supported"] for r in judged),
                                        sum(r["n_citations"] for r in judged)),
            "key_point_recall": ratio(sum(r["kp_covered"] for r in jans), sum(r["kp_total"] for r in jans)),
            "n_judged_questions": len(judged)}
    else:
        m["semantic_llm_judge"] = NOT_RUN
    m["ragas"] = NOT_RUN
    return m
