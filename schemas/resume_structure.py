from pydantic import BaseModel, Field
from typing import Optional


class ContactInfo(BaseModel):
    name: str
    email: str
    phone: Optional[str] = None
    location: Optional[str] = None
    linkedin: Optional[str] = None
    portfolio: Optional[str] = None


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
    bullets: list[str] = Field(default_factory=list)


class ProjectItem(BaseModel):
    title: str
    description: str
    technologies: list[str] = Field(default_factory=list)


class StructuredResume(BaseModel):
    """
    The canonical, stored representation of a resume. raw_text is always
    DERIVED from this via format_structured_resume() (utils/resume_formatter.py) —
    never written independently — so the two can never drift out of sync.
    """
    contact: ContactInfo
    target_role: Optional[str] = None
    summary: Optional[str] = None
    education: list[EducationItem] = Field(default_factory=list)
    experience: list[ExperienceItem] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    projects: list[ProjectItem] = Field(default_factory=list)
