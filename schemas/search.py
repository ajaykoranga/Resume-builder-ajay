from pydantic import BaseModel, Field
from openai import BaseModel


class SearchRequest(BaseModel):
    resume_id: str
    query: str
    top_k: int = 3


class ChunkResult(BaseModel):
    text: str
    score: float


class SearchResponse(BaseModel):
    resume_id: str
    query: str
    top_chunks: list[ChunkResult]


class AskResumeRequest(BaseModel):
    resume_id: str
    question: str
    top_k: int = 3


class AskResumeResponse(BaseModel):
    resume_id: str
    question: str
    answer: str
    chunks_used: list[str]
