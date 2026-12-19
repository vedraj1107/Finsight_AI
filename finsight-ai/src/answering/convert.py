import dataclasses
from src.schemas import RetrievedChunk


def to_chunks(raw) -> list[RetrievedChunk]:
    """Convert Agent 1's retrieve() output (dataclass / dict / object) to our pydantic model."""
    out = []
    for c in raw:
        d = dataclasses.asdict(c) if dataclasses.is_dataclass(c) else (c if isinstance(c, dict) else c.__dict__)
        out.append(RetrievedChunk(**d))
    return out
