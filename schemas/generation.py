from pydantic import BaseModel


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
    tailored_resume: str
    emphasis_summary: list[EmphasisChange]


class GenerateTargetedResumeResponse(BaseModel):
    resume_id: str
    results: list[TargetedResumeResult]   # one entry per requested target_role
