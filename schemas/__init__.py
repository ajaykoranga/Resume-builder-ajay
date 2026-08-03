from .summary import ExperienceRequest, ExperienceResponse, PremiumSummaryResponse
from .search import (
    SearchRequest,
    ChunkResult,
    SearchResponse,
    AskResumeRequest,
    AskResumeResponse,
)
from .analysis import (
    AnalyzeResumeRequest,
    Issue,
    CategoryScore,
    AnalyzeResumeResponse,
)
from .enhancement import (
    EnhanceIssueInput,
    EnhanceResumeRequest,
    EnhancedItem,
    EnhanceResumeResponse,
)

from .processing import ChunkModel, ProcessingResponse

from .generation import (
    GenerateTargetedResumeRequest,
    EmphasisChange,
    GenerateTargetedResumeResponse,
    TargetedResumeResult
)

from .suggestions import (
    SuggestAdditionsRequest,
    SkillSuggestion,
    ProjectSuggestion,
    SuggestAdditionsResponse,
    AcceptSkillSuggestionRequest,
    AcceptProjectSuggestionRequest,
    AcceptSuggestionResponse
)

from .versioning import (
    ResumeVersionSummary,
    ListVersionsResponse,
)

from .auth import SignupRequest, LoginRequest, UserResponse, AuthResponse

from schemas.scratch import CreateResumeFromScratchRequest, CreateResumeFromScratchResponse

from .resume_detail import ResumeDetailResponse
from .resume_structure import (
    ContactInfo,
    EducationItem,
    ExperienceItem,
    ProjectItem,
    StructuredResume,
    SkillGroup,
    AwardItem,
    LanguageItem
)

from .resume_updates import (
    FieldUpdate,
    ApplyResumeUpdatesRequest,
    ApplyResumeUpdatesResponse
)
__all__ = [
    "ExperienceRequest",
    "ExperienceResponse",
    "PremiumSummaryResponse",
    "SearchRequest",
    "ChunkResult",
    "SearchResponse",
    "AskResumeRequest",
    "AskResumeResponse",
    "AnalyzeResumeRequest",
    "Issue",
    "CategoryScore",
    "AnalyzeResumeResponse",
    "EnhanceIssueInput",
    "EnhanceResumeRequest",
    "EnhancedItem",
    "EnhanceResumeResponse",
    "ChunkModel",
    "ProcessingResponse",
    "GenerateTargetedResumeRequest",
    "EmphasisChange",
    "GenerateTargetedResumeResponse",
    "TargetedResumeResult",
    "SuggestAdditionsRequest",
    "SkillSuggestion",
    "ProjectSuggestion",
    "SuggestAdditionsResponse",
    "ResumeVersionSummary",
    "ListVersionsResponse",
    "SignupRequest",
    "LoginRequest",
    "UserResponse",
    "AuthResponse",
    "CreateResumeFromScratchRequest",
    "CreateResumeFromScratchResponse",
    "ResumeDetailResponse",
    "ContactInfo",
    "EducationItem",
    "ExperienceItem",
    "ProjectItem",
    "StructuredResume",
    "FieldUpdate",
    "ApplyResumeUpdatesRequest",
    "ApplyResumeUpdatesResponse",
    "AcceptSkillSuggestionRequest",
    "AcceptProjectSuggestionRequest",
    "AcceptSuggestionResponse",
    "SkillGroup",
    "AwardItem",
    "LanguageItem"
]
