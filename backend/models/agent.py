from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime, timezone
from enum import Enum


class AgentType(str, Enum):
    LEAD_QUALIFIER = "lead_qualifier"
    SUPPORT_AGENT = "support_agent"
    DOCUMENT_PROCESSOR = "document_processor"
    MEETING_SUMMARIZER = "meeting_summarizer"
    GENERAL_ASSISTANT = "general_assistant"
    RESEARCH_AGENT = "research_agent"
    DATA_EXTRACTOR = "data_extractor"


class AgentCapability(str, Enum):
    REASONING = "reasoning"
    RAG = "rag"
    API_CALLS = "api_calls"
    CODE_EXECUTION = "code_execution"
    EMAIL_SEND = "email_send"
    CRM_UPDATE = "crm_update"
    REPORT_GENERATION = "report_generation"


class WorkflowStep(BaseModel):
    step_id: str
    agent: AgentType
    action: str
    status: Literal["pending", "running", "completed", "failed"]
    input_data: dict = Field(default_factory=dict)
    output_data: dict = Field(default_factory=dict)
    error: Optional[str] = None
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    duration_ms: Optional[int] = None


class AgentRequest(BaseModel):
    session_id: str = Field(default_factory=lambda: f"session_{datetime.now(timezone.utc).timestamp()}")
    agent_type: AgentType
    query: str
    context: dict = Field(default_factory=dict)
    capabilities: list[AgentCapability] = Field(default_factory=lambda: [AgentCapability.REASONING])
    user_id: Optional[str] = None
    metadata: dict = Field(default_factory=dict)


class AgentResponse(BaseModel):
    session_id: str
    agent_type: AgentType
    answer: str
    confidence: float = Field(ge=0, le=1)
    steps: list[WorkflowStep] = Field(default_factory=list)
    data: dict = Field(default_factory=dict)
    follow_up_actions: list[str] = Field(default_factory=list)
    duration_ms: int = 0
    tokens_used: int = 0


class AgentLog(BaseModel):
    session_id: str
    agent_type: AgentType
    status: Literal["started", "running", "completed", "failed"]
    message: str
    data: dict = Field(default_factory=dict)
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
