from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class ResumeVersionSummary(BaseModel):
    resume_id: str
    filename: str
    source_type: str
    version_label: Optional[str] = None
    parent_resume_id: Optional[str] = None
    created_at: datetime


class ListVersionsResponse(BaseModel):
    resume_id: str
    versions: list[ResumeVersionSummary]
