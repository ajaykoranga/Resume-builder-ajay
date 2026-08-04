from pydantic import BaseModel, Field
from typing import Optional

from schemas.resume_structure import (
    ContactInfo,
    EducationItem,
    ExperienceItem,
    ProjectItem,
    StructuredResume,
)


class ContactInfo(BaseModel):
    name: str
    email: str
    phone: Optional[str] = None
    location: Optional[str] = None
    linkedin: Optional[str] = None
    portfolio: Optional[str] = None
    photo_url: Optional[str] = None


class EducationItem(BaseModel):
    institution: str
    degree: str
    field_of_study: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    gpa: Optional[str] = None


class ExperienceItem(BaseModel):
    company: str
    title: str
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    # Raw, unpolished bullets from the user — the LLM's job is to strengthen
    # wording/verbs, not to invent content beyond these.
    bullets: list[str] = Field(default_factory=list)


class ProjectItem(BaseModel):
    title: str
    description: str
    technologies: list[str] = Field(default_factory=list)


class CreateResumeFromScratchRequest(BaseModel):
    contact: ContactInfo
    target_role: Optional[str] = None
    # optional user-written blurb about themselves
    summary_input: Optional[str] = None
    education: list[EducationItem] = Field(default_factory=list)
    experience: list[ExperienceItem] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    projects: list[ProjectItem] = Field(default_factory=list)


class CreateResumeFromScratchResponse(BaseModel):
    resume_id: str
    filename: str
    raw_text: str
    structured_data: StructuredResume   # <-- new, for a real preview later
    total_chunks: int
