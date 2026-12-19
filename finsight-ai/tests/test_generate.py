import json
from src.schemas import RetrievedChunk
from src.answering.generate import generate_answer, parse_answer

CH = [RetrievedChunk(chunk_id="AAPL_10K_20251031_ITEM8_017", ticker="AAPL", company="Apple Inc.",
      form="10-K", filing_date="2025-10-31", section="ITEM8",
      text="The Company\u2019s CEO is its CODM.\nSubstantially all of the Company\u2019s hardware products are manufactured by outsourcing partners.")]


class Fake:
    model = "fake"
    def __init__(self, out): self.out, self.calls = out, 0
    def complete(self, system, user):
        self.calls += 1
        return self.out


def good():
    return json.dumps({"answer": "a", "abstained": False, "abstention_reason": None, "claims": [
        {"claim_text": "Hardware is outsourced.", "citations": [{"chunk_id": "AAPL_10K_20251031_ITEM8_017",
         "exact_quote": "Substantially all of the Company's hardware products are manufactured by outsourcing partners"}]}]})


def test_good_answer_straight_vs_curly_apostrophe(tmp_path):
    r = generate_answer("q", CH, Fake(good()), cache_dir=tmp_path)
    assert not r.answer.abstained and len(r.answer.claims) == 1 and not r.rejected_claims


def test_fabricated_citation_rejected_and_abstains(tmp_path):
    bad = json.dumps({"answer": "a", "claims": [{"claim_text": "x", "citations": [
        {"chunk_id": "NOPE", "exact_quote": "y"}]}]})
    r = generate_answer("q", CH, Fake(bad), cache_dir=tmp_path)
    assert r.answer.abstained and len(r.rejected_claims) == 1


def test_json_fence_and_garbage(tmp_path):
    assert parse_answer("```json\n" + good() + "\n```").claims
    r = generate_answer("q", CH, Fake("not json"), cache_dir=tmp_path)
    assert r.answer.abstained and r.error


def test_model_abstention_passthrough(tmp_path):
    out = json.dumps({"answer": "", "claims": [], "abstained": True, "abstention_reason": "not in filings"})
    r = generate_answer("q", CH, Fake(out), cache_dir=tmp_path)
    assert r.answer.abstained and r.answer.abstention_reason == "not in filings"


def test_cache_avoids_second_call(tmp_path):
    f = Fake(good())
    generate_answer("q", CH, f, cache_dir=tmp_path); generate_answer("q", CH, f, cache_dir=tmp_path)
    assert f.calls == 1


def test_no_chunks_abstains_without_llm(tmp_path):
    f = Fake(good())
    assert generate_answer("q", [], f, cache_dir=tmp_path).answer.abstained and f.calls == 0


def test_null_fields_tolerated():
    a = parse_answer('{"answer": null, "claims": null, "abstained": true, "abstention_reason": null}')
    assert a.abstained and a.answer == "" and a.claims == []
    a = parse_answer('{"answer":"x","claims":[{"claim_text":null,"citations":null}],"abstained":false}')
    assert len(a.claims) == 1 and a.claims[0].citations == []


def test_repair_retry_fixes_bad_quote(tmp_path):
    bad = json.dumps({"answer": "a", "claims": [{"claim_text": "c", "citations": [
        {"chunk_id": "AAPL_10K_20251031_ITEM8_017", "exact_quote": "hardware is built by partners"}]}]})

    class Seq(Fake):
        def complete(self, system, user):
            self.calls += 1
            return bad if self.calls == 1 else good()
    f = Seq("")
    r = generate_answer("q2", CH, f, cache_dir=tmp_path)
    assert f.calls == 2 and r.repair_used and not r.answer.abstained and not r.rejected_claims
    assert r.first_pass_mech_valid == 0 and r.first_pass_total_citations == 1


def test_repair_still_bad_abstains(tmp_path):
    bad = json.dumps({"answer": "a", "claims": [{"claim_text": "c", "citations": [
        {"chunk_id": "AAPL_10K_20251031_ITEM8_017", "exact_quote": "nope nope"}]}]})
    f = Fake(bad)
    r = generate_answer("q3", CH, f, cache_dir=tmp_path)
    assert f.calls == 2 and r.answer.abstained and len(r.rejected_claims) == 1
