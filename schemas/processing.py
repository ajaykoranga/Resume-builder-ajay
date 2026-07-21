# schemas/processing.py
from pydantic import BaseModel


class ChunkModel(BaseModel):
    chunk_index: int
    text: str


class ProcessingResponse(BaseModel):
    resume_id: str
    filename: str
    total_chunks: int
    chunks: list[ChunkModel]
