from pydantic import BaseModel
from typing import Optional


class EnhanceIssueInput(BaseModel):
    description: str        # Issue.description from /analyze-resume
    suggestion: str          # Issue.suggestion from /analyze-resume
    original_text: str       # Issue.original_text from /analyze-resume - the line to rewrite
    field_path: Optional[str] = None


class EnhanceResumeRequest(BaseModel):
    resume_id: str
    issues: list[EnhanceIssueInput]


class EnhancedItem(BaseModel):
    original_text: str
    enhanced_text: str
    description: str
    field_path: Optional[str] = None


class EnhanceResumeResponse(BaseModel):
    resume_id: str
    enhanced_items: list[EnhancedItem]
