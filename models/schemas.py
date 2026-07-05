"""Pydantic schemas for API request/response."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field


# --- Auth ---
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: Optional[str] = None
    role: str = "student"


class UserResponse(BaseModel):
    id: int
    email: str
    full_name: Optional[str] = None
    role: str

    class Config:
        from_attributes = True


# --- Concepts ---
class ConceptCreate(BaseModel):
    name: str
    subject: Optional[str] = None
    description: Optional[str] = None


class ConceptUpdate(BaseModel):
    name: Optional[str] = None
    subject: Optional[str] = None
    description: Optional[str] = None


class ConceptResponse(BaseModel):
    id: int
    name: str
    subject: Optional[str] = None
    description: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class PrerequisiteEdgeCreate(BaseModel):
    source_concept_id: int
    target_concept_id: int
    weight: float = 1.0


class PrerequisiteBulkCreate(BaseModel):
    edges: list[PrerequisiteEdgeCreate]


class PrerequisiteItem(BaseModel):
    """One prerequisite (parent) of a concept."""
    concept_id: int
    concept_name: str


# --- Interactions ---
class InteractionCreate(BaseModel):
    student_id: int
    concept_id: int
    timestamp: Optional[datetime] = None
    accuracy: float = Field(ge=0, le=1)
    response_time: Optional[float] = None
    attempts: int = 1
    idempotency_key: Optional[str] = None


class InteractionResponse(BaseModel):
    id: int
    student_id: int
    concept_id: int
    timestamp: datetime
    accuracy: float
    response_time: Optional[float] = None
    attempts: int

    class Config:
        from_attributes = True


# --- Decay ---
class DecayExplanation(BaseModel):
    """Explainability payload for decay predictions."""

    formula: str = "P(t) = exp(-t / (λ * (1 - HS)))"
    lambda_param: float
    half_life: float
    hallucination_score: float
    effective_lambda: float
    time_since_last: float
    parent_contributions: Optional[dict] = None


class DecayStateResponse(BaseModel):
    student_id: int
    concept_id: int
    recall_probability: float
    lambda_param: float
    half_life: float
    last_updated: datetime
    explanation: DecayExplanation


# --- Graph ---
class ConceptExpiryItem(BaseModel):
    concept_id: int
    concept_name: str
    recall_probability: float
    half_life: float
    time_to_threshold: Optional[float] = None  # seconds until P drops below threshold
    cascade_risk: bool = False


class DependencyCollapseItem(BaseModel):
    concept_id: int
    concept_name: str
    parent_concept_id: int
    parent_concept_name: str
    parent_recall: float
    propagated_recall: float
    at_risk: bool


# --- Revision ---
class RevisionItem(BaseModel):
    concept_id: int
    concept_name: str
    priority_score: float
    suggested_revision_date: datetime
    urgency: str  # high, medium, low
    reason: str
    recall_probability: float
