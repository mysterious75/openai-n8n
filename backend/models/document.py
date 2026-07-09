from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime, timezone
from enum import Enum


class DocumentType(str, Enum):
    PDF = "pdf"
    DOCX = "docx"
    TXT = "txt"
    CSV = "csv"
    IMAGE = "image"
    AUDIO = "audio"
    VIDEO = "video"


class ProcessingStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class Document(BaseModel):
    id: str = Field(default_factory=lambda: f"doc_{datetime.now(timezone.utc).timestamp()}")
    filename: str
    type: DocumentType
    size_bytes: int = 0
    content_type: str = "application/octet-stream"
    status: ProcessingStatus = ProcessingStatus.PENDING
    upload_path: Optional[str] = None
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    metadata: dict = Field(default_factory=dict)


class DocumentSummary(BaseModel):
    document_id: str
    filename: str
    summary: str
    key_points: list[str] = Field(default_factory=list)
    action_items: list[str] = Field(default_factory=list)
    entities: list[dict] = Field(default_factory=list)
    sentiment: Optional[str] = None
    language: str = "en"
    word_count: int = 0
    processing_time_ms: int = 0


class ProcessingResult(BaseModel):
    document_id: str
    status: ProcessingStatus
    summary: Optional[DocumentSummary] = None
    extracted_data: dict = Field(default_factory=dict)
    error: Optional[str] = None
    completed_at: Optional[str] = None
