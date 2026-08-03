from pydantic import BaseModel
from typing import Optional
from schemas.resume_structure import StructuredResume


class GenerateTargetedResumeRequest(BaseModel):
    resume_id: str
    # e.g. ["AI Engineer", "MEAN Stack Technical Lead"]
    target_roles: list[str]


class EmphasisChange(BaseModel):
    item: str      # short reference to what changed (a bullet/section)
    action: str     # "emphasized" | "de-emphasized" | "reordered" | "reworded"
    reason: str


class TargetedResumeResult(BaseModel):
    # id of the NEW persisted version (not the original resume_id)
    resume_id: str
    target_role: str
    # always present (rendered text, for display/search)
    tailored_resume: str
    # present only when source resume had structure
    structured_data: Optional[StructuredResume] = None
    emphasis_summary: list[EmphasisChange]


class GenerateTargetedResumeResponse(BaseModel):
    resume_id: str
    results: list[TargetedResumeResult]   # one entry per requested target_role
