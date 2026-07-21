from pydantic import BaseModel, Field
from openai import BaseModel


class ExperienceRequest(BaseModel):
    name: str
    target_role: str
    raw_experience: str = Field(..., min_length=10,
                                description="The unstructured experience text from the resume")


class ExperienceResponse(BaseModel):
    summary_id: str
    name: str
    formatted_summary: str


class PremiumSummaryResponse(BaseModel):
    summary_id: str
    executive_pitch: str
    key_metrics: list[str]
