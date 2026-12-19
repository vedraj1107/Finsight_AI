"""Deterministic citation validator. No LLM. Exact normalised substring match only."""
from __future__ import annotations
import re
from typing import Iterable
from src.schemas import (Answer, AnswerValidation, Citation, CitationValidation,
                         ClaimValidation, RetrievedChunk)

_WS = re.compile(r"\s+")


_PUNCT = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
                        "\u2013": "-", "\u2014": "-", "\u00a0": " "})


def normalise(s: str) -> str:
    """Whitespace + case + curly-quote/dash normalisation. Still an exact substring check."""
    return _WS.sub(" ", s.translate(_PUNCT)).strip().lower()


def validate_citation(c: Citation, chunks_by_id: dict[str, RetrievedChunk]) -> CitationValidation:
    chunk = chunks_by_id.get(c.chunk_id)
    if chunk is None:
        return CitationValidation(chunk_id=c.chunk_id, valid_id=False, quote_found=False,
                                  mechanically_valid=False,
                                  reason="chunk_id not in retrieved set")
    quote = normalise(c.exact_quote)
    if not quote:
        return CitationValidation(chunk_id=c.chunk_id, valid_id=True, quote_found=False,
                                  mechanically_valid=False, reason="empty quote")
    found = quote in normalise(chunk.text)
    return CitationValidation(
        chunk_id=c.chunk_id, valid_id=True, quote_found=found, mechanically_valid=found,
        reason="ok" if found else "quote not found in cited chunk")


def validate_answer(answer: Answer, chunks: Iterable[RetrievedChunk]) -> AnswerValidation:
    by_id = {ch.chunk_id: ch for ch in chunks}
    claims_out, total, vid, qf, mv = [], 0, 0, 0, 0
    for cl in answer.claims:
        cvs = [validate_citation(c, by_id) for c in cl.citations]
        total += len(cvs)
        vid += sum(v.valid_id for v in cvs)
        qf += sum(v.quote_found for v in cvs)
        mv += sum(v.mechanically_valid for v in cvs)
        claims_out.append(ClaimValidation(
            claim_text=cl.claim_text, has_citation=bool(cvs), citations=cvs,
            all_mechanically_valid=bool(cvs) and all(v.mechanically_valid for v in cvs)))
    return AnswerValidation(claims=claims_out, total_citations=total, valid_id_count=vid,
                            quote_found_count=qf, mechanically_valid_count=mv)
