from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from schemas.resume_structure import StructuredResume


class ResumeDetailResponse(BaseModel):
    resume_id: str
    filename: str
    raw_text: str
    structured_data: Optional[StructuredResume] = None
    source_type: str
    version_label: Optional[str] = None
    parent_resume_id: Optional[str] = None
    created_at: datetime
