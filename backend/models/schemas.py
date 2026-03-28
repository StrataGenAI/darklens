"""Pydantic v2 schemas for DarkLens API."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


# ── Enums ────────────────────────────────────────────────────────────

class ThreatType(str, Enum):
    RANSOMWARE = "ransomware"
    DATA_LEAK = "data_leak"
    CREDENTIAL_DUMP = "credential_dump"
    MARKETPLACE = "marketplace"
    EXPLOIT = "exploit"
    PHISHING = "phishing"
    MALWARE = "malware"
    FRAUD = "fraud"
    OTHER = "other"


class CrawlStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Severity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


# ── Crawl Job Schemas ────────────────────────────────────────────────

class CrawlJobCreate(BaseModel):
    target_url: str
    depth: int = Field(default=1, ge=1, le=5)
    category: Optional[str] = None


class CrawlJobResponse(BaseModel):
    id: int
    target_url: str
    depth: int
    category: Optional[str]
    status: CrawlStatus
    pages_found: int
    pages_indexed: int
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Document Schemas ─────────────────────────────────────────────────

class DocumentResponse(BaseModel):
    id: int
    url: str
    threat_type: Optional[str]
    severity: Optional[int]
    summary: Optional[str]
    keywords: Optional[list[str]]
    entities: Optional[list[str]]
    created_at: datetime
    is_pii_redacted: bool

    model_config = {"from_attributes": True}


class ClassificationResult(BaseModel):
    threat_type: str
    severity: int = Field(ge=1, le=10)
    entities: list[str] = []
    keywords: list[str] = []
    language: str = "en"
    summary: str = ""
    is_pii_present: bool = False


# ── Chat / WebSocket Schemas ─────────────────────────────────────────

class ChatMessage(BaseModel):
    content: str
    session_id: Optional[str] = None


class StreamToken(BaseModel):
    type: str  # "token" | "source" | "status" | "end" | "error"
    data: str | dict | list | None = None


class SourceCitation(BaseModel):
    url: str
    title: str
    excerpt: str = ""
    score: float = 0.0
    threat_level: Optional[str] = None


# ── Search Schemas ───────────────────────────────────────────────────

class SearchRequest(BaseModel):
    query: str
    filters: Optional[dict] = None
    limit: int = Field(default=20, le=100)
    offset: int = 0


class SearchResult(BaseModel):
    id: int
    url: str
    title: str
    excerpt: str
    score: float
    threat_type: Optional[str]
    severity: Optional[int]
    fetched_at: Optional[datetime]


class SearchResponse(BaseModel):
    results: list[SearchResult]
    total: int
    query: str


# ── Conversation Schemas ─────────────────────────────────────────────

class ConversationResponse(BaseModel):
    id: int
    session_id: str
    title: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MessageResponse(BaseModel):
    id: int
    role: str
    content: str
    sources: Optional[dict]
    tokens_used: Optional[int]
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Report Schemas ───────────────────────────────────────────────────

# ── Auth Schemas ────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    username: str = Field(..., min_length=3, max_length=100)
    password: str = Field(..., min_length=8)


class LoginRequest(BaseModel):
    email: str
    password: str


class UserResponse(BaseModel):
    id: int
    email: str
    username: str
    role: str
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class AuthResponse(BaseModel):
    token: str
    user: UserResponse


# ── Report Schemas ───────────────────────────────────────────────────

class ReportExportRequest(BaseModel):
    format: str = Field(default="json", pattern="^(json|pdf)$")
    conversation_id: Optional[int] = None
    search_query: Optional[str] = None


class ReportResponse(BaseModel):
    id: str
    format: str
    download_url: str
    created_at: datetime
