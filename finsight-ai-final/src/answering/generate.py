from __future__ import annotations
import hashlib, json, pathlib, re
from src.schemas import Answer, AnswerValidation, GenerationResult, RetrievedChunk
from src.citations.validator import validate_answer
from src.answering.prompt import SYSTEM, PROMPT_VERSION, build_user_prompt, build_repair_suffix

CACHE_DIR = pathlib.Path("data/cache/answers")


def _s(x) -> str:
    return "" if x is None else str(x)


def parse_answer(raw: str) -> Answer:
    """Strict JSON parse with fence stripping; tolerates null fields. Raises ValueError on failure."""
    s = raw.strip()
    s = re.sub(r"^```(?:json)?\s*|\s*```$", "", s)
    try:
        d = json.loads(s)
        if not isinstance(d, dict):
            raise TypeError("not an object")
        claims = []
        for cl in d.get("claims") or []:
            cites = [{"chunk_id": _s(c.get("chunk_id")), "exact_quote": _s(c.get("exact_quote"))}
                     for c in (cl.get("citations") or [])]
            claims.append({"claim_text": _s(cl.get("claim_text")), "citations": cites})
        reason = d.get("abstention_reason")
        return Answer(answer=_s(d.get("answer")), claims=claims, abstained=bool(d.get("abstained")),
                      abstention_reason=None if reason is None else str(reason))
    except Exception as e:
        raise ValueError(f"unparseable model output: {type(e).__name__}") from None


def _cache_key(question, chunks, model) -> str:
    ids = ",".join(sorted(c.chunk_id for c in chunks))
    return hashlib.sha256(f"{question}|{ids}|{PROMPT_VERSION}|{model}".encode()).hexdigest()


def generate_answer(question: str, chunks: list[RetrievedChunk], llm, use_cache: bool = True,
                    cache_dir: pathlib.Path = CACHE_DIR) -> GenerationResult:
    base = dict(question=question, retrieved_chunk_ids=[c.chunk_id for c in chunks],
                prompt_version=PROMPT_VERSION, model=getattr(llm, "model", "unknown"))
    empty_val = AnswerValidation(claims=[], total_citations=0, valid_id_count=0,
                                 quote_found_count=0, mechanically_valid_count=0)
    if not chunks:  # nothing retrieved -> abstain without spending an LLM call
        return GenerationResult(answer=Answer(abstained=True,
                                abstention_reason="No passages were retrieved."),
                                validation=empty_val, **base)
    path = cache_dir / f"{_cache_key(question, chunks, base['model'])}.json"
    if use_cache and path.exists():
        return GenerationResult.model_validate_json(path.read_text(encoding="utf-8"))

    try:
        prompt = build_user_prompt(question, chunks)
        ans = parse_answer(llm.complete(SYSTEM, prompt))
    except (ValueError, RuntimeError) as e:  # safe fallback, never crash the UI
        return GenerationResult(answer=Answer(abstained=True,
                                abstention_reason="Model call or output failed."),
                                validation=empty_val, error=str(e), **base)  # not cached

    val = validate_answer(ans, chunks)
    first = (val.total_citations, val.mechanically_valid_count)
    repaired = False
    if not ans.abstained and any(not cv.all_mechanically_valid for cv in val.claims):
        fails = [f'- chunk_id={c.chunk_id}: "{cit.exact_quote[:200]}" ({c.reason})'
                 for cl, cv in zip(ans.claims, val.claims) for cit, c in zip(cl.citations, cv.citations)
                 if not c.mechanically_valid]
        if not fails:  # claim with no citations at all
            fails = ["- a claim had no citation"]
        try:  # one capped repair attempt; keep first answer if it fails
            ans2 = parse_answer(llm.complete(SYSTEM, prompt + build_repair_suffix(fails)))
            ans, val, repaired = ans2, validate_answer(ans2, chunks), True
        except (ValueError, RuntimeError):
            pass
    kept, rejected = [], []
    for cl, cv in zip(ans.claims, val.claims):
        (kept if cv.all_mechanically_valid else rejected).append(cl)
    if not ans.abstained and not kept:
        ans = Answer(abstained=True, abstention_reason=
                     "No claim had a mechanically valid citation (unsupported claims rejected).")
    elif not ans.abstained:
        ans = ans.model_copy(update={"claims": kept})
    res = GenerationResult(answer=ans, validation=val, rejected_claims=rejected, repair_used=repaired,
                           first_pass_total_citations=first[0], first_pass_mech_valid=first[1], **base)
    if use_cache:
        cache_dir.mkdir(parents=True, exist_ok=True)
        path.write_text(res.model_dump_json(indent=2), encoding="utf-8")
    return res
