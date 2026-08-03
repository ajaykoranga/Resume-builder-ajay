from pydantic import BaseModel
from schemas.resume_structure import StructuredResume


class FieldUpdate(BaseModel):
    field_path: str
    new_text: str


class ApplyResumeUpdatesRequest(BaseModel):
    resume_id: str
    updates: list[FieldUpdate]


class ApplyResumeUpdatesResponse(BaseModel):
    resume_id: str
    structured_data: StructuredResume
    raw_text: str
