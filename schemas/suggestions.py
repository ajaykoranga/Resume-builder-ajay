from pydantic import BaseModel


class SuggestAdditionsRequest(BaseModel):
    resume_id: str


class SkillSuggestion(BaseModel):
    skill: str
    reason: str   # why this would strengthen the resume


class ProjectSuggestion(BaseModel):
    title: str
    description: str   # a concrete, buildable idea - not vague
    reason: str          # what it would demonstrate to a recruiter


class SuggestAdditionsResponse(BaseModel):
    resume_id: str
    suggested_skills: list[SkillSuggestion]
    suggested_projects: list[ProjectSuggestion]
