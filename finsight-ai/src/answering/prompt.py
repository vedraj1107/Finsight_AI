PROMPT_VERSION = "v2"  # v2 = v1 + one repair retry when quotes fail validation
MAX_CHUNK_CHARS = 4000

SYSTEM = """You are FinSight AI, a research assistant for SEC 10-K filings. Not investment advice.
Answer ONLY from the numbered passages. Never use outside knowledge.
Return ONLY JSON, no markdown:
{"answer": str, "claims": [{"claim_text": str, "citations": [{"chunk_id": str, "exact_quote": str}]}], "abstained": bool, "abstention_reason": str|null}
Rules:
- chunk_id must be copied exactly from the passage header, never the passage number.
- exact_quote must be copied verbatim (one or two sentences) from that passage.
- Every factual claim needs at least one citation. Split multi-source claims.
- Do not do arithmetic. Report figures as stated and name the filing year.
- If the passages do not establish the answer, set abstained=true, claims=[], and explain briefly.
- No buy/sell advice, price targets or predictions."""


def build_user_prompt(question: str, chunks) -> str:
    parts = []
    for i, c in enumerate(chunks, 1):
        text = c.text[:MAX_CHUNK_CHARS]
        parts.append(f"[Passage {i}] chunk_id={c.chunk_id} | {c.company} {c.form} filed {c.filing_date} | {c.section}\n{text}")
    return "PASSAGES:\n\n" + "\n\n".join(parts) + f"\n\nQUESTION: {question}\nJSON:"


def build_repair_suffix(failures: list[str]) -> str:
    return ("\n\nYour previous answer had citations that FAILED validation:\n" + "\n".join(failures) +
            "\nReturn the full JSON again. Every exact_quote must be copied character-for-character from the "
            "cited passage (no ellipses, no paraphrase, no joining separate sentences). Use only chunk_ids "
            "from the passages above. If you cannot quote support verbatim, drop that claim or set abstained=true.")
