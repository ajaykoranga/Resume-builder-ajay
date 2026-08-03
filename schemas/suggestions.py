from pydantic import BaseModel, Field
from schemas.resume_structure import StructuredResume


class SuggestAdditionsRequest(BaseModel):
    resume_id: str


class SkillSuggestion(BaseModel):
    skill: str
    reason: str


class ProjectSuggestion(BaseModel):
    title: str
    description: str
    reason: str


class SuggestAdditionsResponse(BaseModel):
    resume_id: str
    suggested_skills: list[SkillSuggestion]
    suggested_projects: list[ProjectSuggestion]


class AcceptSkillSuggestionRequest(BaseModel):
    resume_id: str
    skill: str


class AcceptProjectSuggestionRequest(BaseModel):
    resume_id: str
    title: str
    description: str
    # optional - suggestions don't propose tech, user can add
    technologies: list[str] = Field(default_factory=list)


class AcceptSuggestionResponse(BaseModel):
    resume_id: str
    structured_data: StructuredResume
    raw_text: str
