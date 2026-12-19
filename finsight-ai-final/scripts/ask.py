"""Usage: python scripts/ask.py "question" [--ticker AAPL] [--form 10-K] [--top-k 6]"""
import argparse, dataclasses, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from src.answering.llm import GeminiClient, load_env
from src.answering.generate import generate_answer
from src.schemas import RetrievedChunk

ap = argparse.ArgumentParser()
ap.add_argument("question"); ap.add_argument("--ticker"); ap.add_argument("--form")
ap.add_argument("--top-k", type=int, default=6)
a = ap.parse_args()
load_env()
from src.retrieval.retrieve import retrieve  # Agent 1's function, imported only
raw = retrieve(a.question, ticker=a.ticker, form=a.form, top_k=a.top_k)
chunks = [RetrievedChunk(**(dataclasses.asdict(c) if dataclasses.is_dataclass(c)
          else c if isinstance(c, dict) else c.__dict__)) for c in raw]
r = generate_answer(a.question, chunks, GeminiClient())
print(r.model_dump_json(indent=2))
