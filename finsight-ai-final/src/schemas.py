"""Agent 2 schemas. RetrievedChunk mirrors the handoff contract; verify against HANDOFF.md."""
from __future__ import annotations
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class RetrievedChunk(BaseModel):
    """Mirrors Agent 1 HANDOFF.md. Extra fields are ignored so Agent 1 can add more."""
    model_config = ConfigDict(extra="ignore")
    chunk_id: str
    text: str
    source_url: str = ""
    ticker: str = ""
    company: str = ""
    form: str = ""
    filing_date: str = ""
    accession_number: str = ""
    section: str = ""
    section_title: str = ""
    chunk_index: Optional[int] = None
    has_table: bool = False
    vector_rank: Optional[int] = None
    bm25_rank: Optional[int] = None
    vector_score: Optional[float] = None
    bm25_score: Optional[float] = None
    fused_rank: Optional[int] = None
    fused_score: Optional[float] = None


class Citation(BaseModel):
    chunk_id: str
    exact_quote: str


class Claim(BaseModel):
    claim_text: str
    citations: list[Citation] = Field(default_factory=list)


class Answer(BaseModel):
    answer: str = ""
    claims: list[Claim] = Field(default_factory=list)
    abstained: bool = False
    abstention_reason: Optional[str] = None


class CitationValidation(BaseModel):
    chunk_id: str
    valid_id: bool
    quote_found: bool
    mechanically_valid: bool
    reason: str
    # Semantic support is judged separately (LLM judge / human). None = not judged.
    semantically_supported: Optional[bool] = None


class ClaimValidation(BaseModel):
    claim_text: str
    has_citation: bool
    citations: list[CitationValidation]
    all_mechanically_valid: bool


class AnswerValidation(BaseModel):
    claims: list[ClaimValidation]
    total_citations: int
    valid_id_count: int
    quote_found_count: int
    mechanically_valid_count: int


class GenerationResult(BaseModel):
    question: str
    answer: Answer
    validation: AnswerValidation
    rejected_claims: list[Claim] = Field(default_factory=list)  # failed mechanical check
    retrieved_chunk_ids: list[str] = Field(default_factory=list)
    prompt_version: str = ""
    model: str = ""
    error: Optional[str] = None
    repair_used: bool = False
    first_pass_total_citations: Optional[int] = None
    first_pass_mech_valid: Optional[int] = None
