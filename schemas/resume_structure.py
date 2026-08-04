from pydantic import BaseModel, Field
from typing import Optional


class ContactInfo(BaseModel):
    name: str
    email: Optional[str] = None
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
    location: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    bullets: list[str] = Field(default_factory=list)


class ProjectItem(BaseModel):
    title: str
    description: str
    date_range: Optional[str] = None
    technologies: list[str] = Field(default_factory=list)


class SkillGroup(BaseModel):
    """
    Replaces a flat skills list - real resumes (like yours) group skills into
    categories with an optional proficiency label (e.g. "Advanced"). category
    defaults to "Skills" so a resume with no natural grouping still works.
    """
    category: str = "Skills"
    proficiency: Optional[str] = None
    items: list[str] = Field(default_factory=list)


class AwardItem(BaseModel):
    title: str
    issuer: Optional[str] = None
    date: Optional[str] = None


class LanguageItem(BaseModel):
    language: str
    # e.g. "Native", "Professional", "Conversational"
    proficiency: Optional[str] = None


class StructuredResume(BaseModel):
    """
    The canonical, stored representation of a resume. raw_text is always
    DERIVED from this via format_structured_resume() - never written
    independently - so the two can never drift out of sync.
    """
    contact: ContactInfo
    target_role: Optional[str] = None
    summary: Optional[str] = None
    education: list[EducationItem] = Field(default_factory=list)
    experience: list[ExperienceItem] = Field(default_factory=list)
    skill_groups: list[SkillGroup] = Field(
        default_factory=list)  # <-- replaces skills: list[str]
    projects: list[ProjectItem] = Field(default_factory=list)
    awards: list[AwardItem] = Field(default_factory=list)          # <-- new
    languages: list[LanguageItem] = Field(default_factory=list)    # <-- new
