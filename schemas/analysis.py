from pydantic import BaseModel
from typing import Optional


class AnalyzeResumeRequest(BaseModel):
    resume_id: str


class Issue(BaseModel):
    category: str
    severity: str
    description: str
    suggestion: str
    # source_text: Optional[str] = None
    original_text: str | None = None


class CategoryScore(BaseModel):
    category: str
    score: int


class AnalyzeResumeResponse(BaseModel):
    resume_id: str
    overall_score: int
    category_scores: list[CategoryScore]
    issues: list[Issue]
    word_count: int
