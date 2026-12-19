import json, pathlib
from src.schemas import Answer, Claim, Citation, RetrievedChunk
from src.citations.validator import normalise, validate_citation, validate_answer

FX = pathlib.Path(__file__).parent / "fixtures" / "mock_chunks.json"
CHUNKS = [RetrievedChunk(**c) for c in json.loads(FX.read_text())]
BY_ID = {c.chunk_id: c for c in CHUNKS}


def test_valid_id_and_exact_quote():
    r = validate_citation(Citation(chunk_id="FIXTURE_MSFT_10K_2024_ITEM1_001",
                                   exact_quote="develops and supports software"), BY_ID)
    assert r.valid_id and r.quote_found and r.mechanically_valid


def test_unknown_id_fails():
    r = validate_citation(Citation(chunk_id="FAKE_ID", exact_quote="x"), BY_ID)
    assert not r.valid_id and not r.mechanically_valid


def test_quote_mismatch_fails():
    r = validate_citation(Citation(chunk_id="FIXTURE_MSFT_10K_2024_ITEM1_001",
                                   exact_quote="builds rockets"), BY_ID)
    assert r.valid_id and not r.quote_found and not r.mechanically_valid


def test_whitespace_and_case_normalisation():
    r = validate_citation(Citation(chunk_id="FIXTURE_MSFT_10K_2024_ITEM1_001",
                                   exact_quote="MICROSOFT develops\nand   supports"), BY_ID)
    assert r.mechanically_valid


def test_empty_quote_fails():
    r = validate_citation(Citation(chunk_id="FIXTURE_MSFT_10K_2024_ITEM1_001", exact_quote="  "), BY_ID)
    assert not r.mechanically_valid


def test_wrong_chunk_for_quote_fails():
    r = validate_citation(Citation(chunk_id="FIXTURE_AAPL_10K_2024_ITEM1A_001",
                                   exact_quote="develops and supports software"), BY_ID)
    assert not r.mechanically_valid


def test_answer_counts_and_uncited_claim():
    a = Answer(answer="x", claims=[
        Claim(claim_text="ok", citations=[Citation(chunk_id="FIXTURE_AAPL_10K_2024_ITEM1A_001",
                                                   exact_quote="supply chain risks")]),
        Claim(claim_text="bad", citations=[Citation(chunk_id="NOPE", exact_quote="q")]),
        Claim(claim_text="uncited", citations=[]),
    ])
    v = validate_answer(a, CHUNKS)
    assert v.total_citations == 2 and v.mechanically_valid_count == 1 and v.valid_id_count == 1
    assert not v.claims[2].has_citation
