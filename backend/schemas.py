from typing import Literal, Optional
from pydantic import BaseModel, Field, ConfigDict


class AnalyzeRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    request: str = Field(min_length=3, max_length=12000)


class Requirement(BaseModel):
    id: str
    text: str

    status: Literal[
        "confirmed",
        "unclear",
        "missing"
    ]

    kind: Literal[
        "deliverable",
        "feature",
        "constraint",
        "timeline",
        "responsibility",
        "acceptance_criteria",
        "exclusion",
        "other"
    ]

    source_quote: Optional[str] = None
    condition: Optional[str] = None
    evidence_verified: bool = False
    review_required: bool = True


class Decision(BaseModel):
    id: str
    question: str
    reason: str

    status: Literal["open", "resolved"] = "open"


class DependencyLink(BaseModel):
    decision_id: str
    requirement_id: str
    reason: str
    approved: bool = False


class AnalysisResponse(BaseModel):
    original_request: str
    requirements: list[Requirement]
    decisions: list[Decision]
    links: list[DependencyLink]