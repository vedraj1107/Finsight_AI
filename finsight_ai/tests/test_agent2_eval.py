from src.schemas import RetrievedChunk
from src.evaluation.agent2_metrics import load_dataset, is_relevant, first_relevant_rank, aggregate, ratio


def C(i, t, s, tx): return RetrievedChunk(chunk_id=i, ticker=t, section=s, text=tx)


def test_dataset_shape():
    qs = load_dataset()["questions"]
    assert 25 <= len(qs) <= 30
    assert sum(not q["expected_answerable"] for q in qs) >= 5
    assert len({q["question_id"] for q in qs}) == len(qs)
    for q in qs:
        for f in ("question", "ticker", "expected_answerable", "relevant_sections",
                  "relevant_chunk_ids", "expected_key_points", "category"):
            assert f in q


def test_relevance_and_rank():
    q = {"ticker": "AAPL", "relevant_sections": ["ITEM1A"], "relevant_keywords": ["tariff"]}
    ch = [C("a", "MSFT", "ITEM1A", "tariff"), C("b", "AAPL", "ITEM8", "tariff"),
          C("c", "AAPL", "ITEM1A", "Tariffs hurt")]
    assert [is_relevant(c, q) for c in ch] == [False, False, True]
    assert first_relevant_rank(ch, q) == 3


def rec(**kw):
    base = dict(expected_answerable=True, first_relevant_rank=1, error=None, abstained=False, n_claims=2,
                n_claims_cited_valid=2, n_citations=2, n_valid_id=2, n_quote_found=2, n_mech_valid=2,
                kp_total=0, kp_covered=0, judged=False)
    base.update(kw); return base


def test_aggregate_values_and_denominators():
    recs = [rec(), rec(first_relevant_rank=4, n_citations=2, n_valid_id=1, n_quote_found=0, n_mech_valid=0,
                       n_claims_cited_valid=0),
            rec(expected_answerable=False, first_relevant_rank=None, abstained=True, n_claims=0,
                n_claims_cited_valid=0, n_citations=0, n_valid_id=0, n_quote_found=0, n_mech_valid=0),
            rec(expected_answerable=False, first_relevant_rank=None, abstained=False, n_claims=0,
                n_claims_cited_valid=0, n_citations=0, n_valid_id=0, n_quote_found=0, n_mech_valid=0)]
    m = aggregate(recs)
    assert m["retrieval_hit_rate_at_k"]["@1"] == ratio(1, 2) | {"value": 0.5}
    assert m["retrieval_hit_rate_at_k"]["@5"]["num"] == 2
    assert m["abstention"]["correct_abstain_on_unanswerable"]["value"] == 0.5
    assert m["citations"]["mechanical_validity_rate"] == {"num": 2, "den": 4, "value": 0.5}
    assert m["citations"]["invalid_id_rate"]["num"] == 1
    assert m["semantic_llm_judge"] == "Not run" and m["ragas"] == "Not run"


def test_zero_denominator_is_none_not_hidden():
    m = aggregate([rec(expected_answerable=False, first_relevant_rank=None, abstained=True, n_claims=0,
                       n_claims_cited_valid=0, n_citations=0, n_valid_id=0, n_quote_found=0, n_mech_valid=0)])
    assert m["citations"]["mechanical_validity_rate"] == {"num": 0, "den": 0, "value": None}
