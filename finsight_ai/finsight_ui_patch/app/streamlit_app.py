"""FinSight AI dashboard (Agent 2). Run: streamlit run app/streamlit_app.py"""
import glob, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import html
import streamlit as st
from app.style import inject, HERO
from src.answering.llm import load_env

st.set_page_config(page_title="FinSight AI | Ask the filings", page_icon=str(ROOT / "app" / "favicon.png"), layout="wide")
inject()
load_env(str(ROOT / ".env"))
RESULTS = ROOT / "data" / "eval" / "agent2" / "results"
LABEL = {"AAPL": "Apple (AAPL)", "MSFT": "Microsoft (MSFT)"}


def esc(t: str) -> str:
    return t.replace("\n", " ").replace("$", r"\$")


def citation_card(cit, status, chunks):
    ch = chunks.get(cit["chunk_id"])
    with st.container(border=True):
        ok = bool(status and status["mechanically_valid"])
        label = "Verified quote" if ok else "Rejected: " + html.escape(status["reason"] if status else "unchecked")
        st.markdown(f'<span class="stamp {"ok" if ok else "bad"}">{label}</span> <code>{html.escape(cit["chunk_id"])}</code>',
                    unsafe_allow_html=True)
        if ch:
            st.caption(f"{ch.company} · {ch.form} · filed {ch.filing_date} · {ch.section} {ch.section_title}")
            if ch.source_url:
                st.markdown(f"[Open filing on SEC.gov]({ch.source_url})")
        st.markdown("> " + esc(cit["exact_quote"]))
        st.caption("Semantic support: not judged here (mechanical check only)")


def ask_tab(ticker, form, top_k):
    st.markdown(HERO, unsafe_allow_html=True)
    q = st.text_input("Ask a question about the filings", placeholder="Where are Apple's hardware products manufactured?")
    if not st.button("Ask", type="primary") or not q.strip():
        return
    from src.answering.llm import GeminiClient
    from src.answering.generate import generate_answer
    from src.answering.convert import to_chunks
    try:
        from src.retrieval.retrieve import retrieve  # Agent 1's function, imported only
        with st.spinner("Retrieving..."):
            chunks = to_chunks(retrieve(q, ticker=ticker, form=form, top_k=top_k))
        with st.spinner("Generating answer..."):
            res = generate_answer(q, chunks, GeminiClient())
    except Exception as e:  # never show secrets; message only
        st.error(f"Something failed: {type(e).__name__}: {str(e)[:200]}")
        return
    by_id = {c.chunk_id: c for c in chunks}
    vmap = {cl.claim_text: cl.citations for cl in res.validation.claims}
    if res.error:
        st.warning(f"Model/parse error, nothing to show: {res.error}")
    if res.answer.abstained:
        st.warning("**Not enough evidence in the retrieved filings.**  " + (res.answer.abstention_reason or ""))
    else:
        st.subheader("Answer")
        st.write(res.answer.answer)
        st.subheader("Evidence")
        for n, cl in enumerate(res.answer.claims, 1):
            st.markdown(f'<span class="claimno">{n:02d}</span> **{esc(html.escape(cl.claim_text))}**', unsafe_allow_html=True)
            for i, cit in enumerate(cl.citations):
                sts = vmap.get(cl.claim_text, [])
                citation_card(cit.model_dump(), sts[i].model_dump() if i < len(sts) else None, by_id)
    if res.rejected_claims:
        with st.expander(f"{len(res.rejected_claims)} claim(s) rejected (citation failed validation)"):
            for cl in res.rejected_claims:
                st.markdown(f"**{esc(cl.claim_text)}**")
                for i, cit in enumerate(cl.citations):
                    sts = vmap.get(cl.claim_text, [])
                    why = sts[i].reason if i < len(sts) else "?"
                    st.caption(f"{cit.chunk_id} — {why}")
                    st.markdown("> " + esc(cit.exact_quote))
    v = res.validation
    st.caption(f"Citations: {v.mechanically_valid_count}/{v.total_citations} mechanically valid · "
               f"model: {res.model} · prompt {res.prompt_version}" + (" · repair retry used" if res.repair_used else ""))
    with st.expander(f"Retrieved passages ({len(chunks)})"):
        for c in chunks:
            st.markdown(f"`{c.chunk_id}` · {c.section} · fused rank {c.fused_rank}")
            st.caption(esc(c.text[:250]) + "...")


def load_runs():
    runs = []
    for p in sorted(glob.glob(str(RESULTS / "*.json"))):
        try:
            d = json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
            runs.append((pathlib.Path(p).name, d))
        except Exception:
            continue
    return sorted(runs, key=lambda r: r[1]["meta"]["timestamp_utc"])


ROWS = [  # (section, label, path, is_rate)
    ("Retrieval (hit-rate)", "Hit@1", ["retrieval_hit_rate_at_k", "@1"]),
    ("Retrieval (hit-rate)", "Hit@3", ["retrieval_hit_rate_at_k", "@3"]),
    ("Retrieval (hit-rate)", "Hit@5", ["retrieval_hit_rate_at_k", "@5"]),
    ("Retrieval (hit-rate)", "Hit@10", ["retrieval_hit_rate_at_k", "@10"]),
    ("Abstention", "Correct abstain (unanswerable)", ["abstention", "correct_abstain_on_unanswerable"]),
    ("Abstention", "False abstain (answerable)", ["abstention", "false_abstain_on_answerable"]),
    ("Abstention", "Overall correctness", ["abstention", "overall_correctness"]),
    ("Citations (mechanical)", "Quote validity", ["citations", "mechanical_validity_rate"]),
    ("Citations (mechanical)", "Invalid-ID rate", ["citations", "invalid_id_rate"]),
    ("Citations (mechanical)", "Coverage (answerable)", ["citations", "coverage_answerable"]),
    ("Semantic (LLM judge)", "Claim support", ["semantic_llm_judge", "claim_support_rate_answerable"]),
    ("Semantic (LLM judge)", "Citation precision", ["semantic_llm_judge", "citation_precision"]),
    ("Semantic (LLM judge)", "Key-point recall", ["semantic_llm_judge", "key_point_recall"]),
]


def get(m, path):
    cur = m
    for k in path:
        if not isinstance(cur, dict) or k not in cur:
            return None
        cur = cur[k]
    return cur if isinstance(cur, dict) else None


def fmt(x):
    if x is None:
        return "Not run"
    return "n/a (0 items)" if x["value"] is None else f"{x['value']:.1%} ({x['num']}/{x['den']})"


def eval_tab():
    runs = load_runs()
    if not runs:
        st.info("Not run. Execute `python scripts/run_eval.py --tag baseline --judge` first.")
        return
    names = [n for n, _ in runs]
    base_default = max([i for i, (_, d) in enumerate(runs) if d["meta"]["tag"] == "baseline"], default=0)
    c1, c2 = st.columns(2)
    bi = names.index(c1.selectbox("Baseline run", names, index=base_default))
    ci = names.index(c2.selectbox("Current run", names, index=len(names) - 1))
    (bn, b), (cn, c) = runs[bi], runs[ci]
    for col, label, d in ((c1, "Baseline", b), (c2, "Current", c)):
        m = d["meta"]
        col.caption(f"{label}: {m['timestamp_utc'][:19]}Z · {m['n_questions_run']} questions · dataset {m['dataset_version']} · "
                    f"{m['model']} · prompt {m['prompt_version']} · judge={'on' if m['judge'] else 'off'}")
    if b["meta"]["dataset_version"] != c["meta"]["dataset_version"] or b["meta"]["n_questions_run"] != c["meta"]["n_questions_run"]:
        st.error("Runs use different datasets / question counts. Comparison is not valid.")
    mb, mc = b["metrics"], c["metrics"]
    st.write(f"Questions: {mc['n_questions']} ({mc['n_answerable']} answerable, {mc['n_unanswerable']} unanswerable) · "
             f"generation errors: {mc['n_generation_errors']} · Ragas: {mc['ragas']}")
    rows = []
    for sec, label, path in ROWS:
        vb, vc = get(mb, path), get(mc, path)
        delta = ""
        if vb and vc and vb["value"] is not None and vc["value"] is not None and bi != ci:
            delta = f"{(vc['value'] - vb['value']) * 100:+.1f} pp"
        rows.append({"Group": sec, "Metric": label, "Baseline": fmt(vb), "Current": fmt(vc), "Δ": delta})
    st.dataframe(rows, hide_index=True)
    if bi == ci:
        st.caption("Baseline and current are the same run.")
    with st.expander("Per-question results (current run)"):
        st.dataframe([{k: r[k] for k in ("question_id", "category", "expected_answerable", "abstained",
                       "first_relevant_rank", "n_mech_valid", "n_citations", "error")} for r in c["records"]],
                     hide_index=True)


with st.sidebar:
    st.title("FinSight AI")
    t = st.selectbox("Company", ["All", "AAPL", "MSFT"], format_func=lambda x: LABEL.get(x, x))
    f = st.selectbox("Form", ["All", "10-K"])
    k = st.slider("Passages for the answer", 3, 8, 6)
tab1, tab2 = st.tabs(["Ask", "Evaluation"])
with tab1:
    ask_tab(None if t == "All" else t, None if f == "All" else f, k)
with tab2:
    eval_tab()
