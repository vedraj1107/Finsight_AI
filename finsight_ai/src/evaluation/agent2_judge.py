"""Optional LLM judge for SEMANTIC support. Reported separately from mechanical validity."""
from __future__ import annotations
import json, re

SYSTEM = ('You are a strict evaluator. For each claim, answer true only if its quotes logically support '
          'the claim. For each key point, answer true only if the answer text states it. '
          'Return ONLY JSON: {"claims":[bool,...],"key_points":[bool,...]} with the same lengths and order as given.')


def judge(llm, answer_text: str, claims: list[dict], key_points: list[str]) -> dict | None:
    """claims: [{"claim": str, "quotes": [str]}]. Returns None if the judge output is unusable."""
    if not claims and not key_points:
        return {"claims": [], "key_points": []}
    user = json.dumps({"answer": answer_text, "claims": claims, "key_points": key_points}, ensure_ascii=False)
    try:
        raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", llm.complete(SYSTEM, user).strip())
        d = json.loads(raw)
        if len(d["claims"]) != len(claims) or len(d["key_points"]) != len(key_points):
            return None
        return {"claims": [bool(x) for x in d["claims"]], "key_points": [bool(x) for x in d["key_points"]]}
    except Exception:
        return None
