from pydantic import BaseModel, Field, EmailStr
from typing import Optional, Literal
from datetime import datetime, timezone
from enum import Enum


class LeadSource(str, Enum):
    WEBSITE_FORM = "website_form"
    EMAIL = "email"
    CHAT = "chat"
    SOCIAL = "social"
    REFERRAL = "referral"
    COLD_OUTREACH = "cold_outreach"
    API = "api"


class LeadStatus(str, Enum):
    NEW = "new"
    QUALIFIED = "qualified"
    DISQUALIFIED = "disqualified"
    CONTACTED = "contacted"
    CONVERTED = "converted"
    LOST = "lost"


class LeadIntent(str, Enum):
    PURCHASE = "purchase"
    PARTNERSHIP = "partnership"
    DEMO = "demo"
    SUPPORT = "support"
    INFORMATION = "information"
    OTHER = "other"


class Lead(BaseModel):
    id: str = Field(default_factory=lambda: f"lead_{datetime.now(timezone.utc).timestamp()}")
    name: str
    email: EmailStr
    phone: Optional[str] = None
    company: Optional[str] = None
    role: Optional[str] = None
    source: LeadSource = LeadSource.API
    message: str
    metadata: dict = Field(default_factory=dict)
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class LeadQualification(BaseModel):
    lead_id: str
    score: float = Field(ge=0, le=100)
    intent: LeadIntent
    confidence: float = Field(ge=0, le=1)
    summary: str
    personalized_reply: str
    recommended_action: str
    next_steps: list[str] = Field(default_factory=list)
    segments: list[str] = Field(default_factory=list)
    disqualified_reason: Optional[str] = None


class LeadScore(BaseModel):
    total: float = Field(ge=0, le=100)
    budget_fit: float = Field(ge=0, le=100)
    authority: float = Field(ge=0, le=100)
    need_urgency: float = Field(ge=0, le=100)
    timeline: float = Field(ge=0, le=100)
    engagement: float = Field(ge=0, le=100)
