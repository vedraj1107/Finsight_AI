# Agent 2 evaluation (citations + generation)
Run: `python scripts/run_eval.py --tag baseline [--judge]`  (results in `data/eval/agent2/results/`)
Dataset: `data/eval/agent2/questions.json` (v1, 28 questions, 6 unanswerable). Keep it fixed when comparing runs.

Retrieval label rule: chunk is relevant if ticker (when given) + section in `relevant_sections` + any `relevant_keywords` in text
(any filing year). Hit-rate@k = answerable questions with a relevant chunk in top k / answerable questions. Rough, hand-labelled.

Formulas (all report numerator/denominator; zero denominator -> null, never hidden):
- mechanical_validity_rate = citations with valid ID and exact normalised quote / all citations
- invalid_id_rate = citations whose chunk_id was not retrieved / all citations
- coverage_answerable = claims with >=1 mechanically valid citation / all claims (answerable questions)
- abstention: correct abstain on unanswerable, false abstain on answerable
- LLM judge (only with --judge, separate from mechanical): claim_support_rate, citation_precision
  (citations of mechanically valid AND judged-supported claims / all citations), key_point_recall
- Ragas: not integrated yet ("Not run").
Normalisation: whitespace, case, curly quotes/dashes. Questions whose generation errored are excluded from generation metrics and counted in n_generation_errors.
