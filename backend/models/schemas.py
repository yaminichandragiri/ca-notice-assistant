"""
Pydantic models for the CA Notice Assistant.
Every request / response contract lives here.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


# ── Enums ──────────────────────────────────────────────────────────────

class NoticeType(str, Enum):
    """Supported Indian tax-notice categories."""
    GST_SCN_73 = "GST SCN u/s 73"
    GST_SCN_74 = "GST SCN u/s 74"
    GST_ASMT10 = "GST ASMT-10 (Scrutiny)"
    GST_DRC01 = "GST DRC-01 (Show Cause)"
    GST_DRC01A = "GST DRC-01A (Intimation)"
    GST_REG17 = "GST REG-17 (Registration Cancellation)"
    IT_143_1 = "IT Intimation u/s 143(1)"
    IT_143_2 = "IT Scrutiny Notice u/s 143(2)"
    IT_143_3 = "IT Assessment Order u/s 143(3)"
    IT_144 = "IT Best Judgment Assessment u/s 144"
    IT_147_148 = "IT Reassessment Notice u/s 147/148"
    IT_156 = "IT Demand Notice u/s 156"
    IT_245 = "IT Set-off Notice u/s 245"
    UNKNOWN = "Unknown / Unclassified"


class Urgency(str, Enum):
    CRITICAL = "CRITICAL"   # ≤7 days remaining
    HIGH = "HIGH"           # 8-15 days
    MEDIUM = "MEDIUM"       # 16-30 days
    LOW = "LOW"             # >30 days


class NoticeStatus(str, Enum):
    UPLOADED = "uploaded"
    ANALYSED = "analysed"
    DRAFTED = "drafted"
    REVIEWED = "reviewed"
    APPROVED = "approved"


# ── Analysis models ───────────────────────────────────────────────────

class NoticeAnalysis(BaseModel):
    """Structured output from the LLM analysis step."""
    notice_type: NoticeType = Field(
        description="Classified type of the tax notice"
    )
    sections_cited: list[str] = Field(
        default_factory=list,
        description="Statutory sections referenced in the notice (e.g. 'Section 73(1) CGST Act')"
    )
    assessment_year: Optional[str] = Field(
        None, description="Assessment year, e.g. 'AY 2023-24'"
    )
    tax_period: Optional[str] = Field(
        None, description="Tax period covered, e.g. 'April 2023 – March 2024'"
    )
    demand_amount: Optional[float] = Field(
        None, description="Total demand/tax amount in ₹"
    )
    issue_date: Optional[str] = Field(
        None, description="Date the notice was issued (YYYY-MM-DD)"
    )
    response_deadline: Optional[str] = Field(
        None, description="Deadline to respond (YYYY-MM-DD)"
    )
    key_issues: list[str] = Field(
        default_factory=list,
        description="Bullet-point list of issues raised in the notice"
    )
    summary: str = Field(
        description="Plain-English summary of the notice for quick review"
    )
    urgency: Urgency = Field(
        default=Urgency.MEDIUM,
        description="How urgent this notice is based on remaining time"
    )


# ── Draft response models ────────────────────────────────────────────

class DraftResponse(BaseModel):
    """AI-generated draft reply to the notice."""
    response_text: str = Field(
        description="Full draft response text, ready for CA review"
    )
    points_addressed: list[str] = Field(
        default_factory=list,
        description="Issues from the notice that the draft addresses"
    )
    legal_references: list[str] = Field(
        default_factory=list,
        description="Sections, rules, circulars cited in the response"
    )
    disclaimer: str = Field(
        default=(
            "DISCLAIMER: This is an AI-generated draft. It must be reviewed, "
            "edited, and approved by a qualified Chartered Accountant before "
            "submission. This tool does not replace professional legal judgment."
        ),
        description="Mandatory disclaimer attached to every draft"
    )


# ── Core notice model ────────────────────────────────────────────────

class Notice(BaseModel):
    """Primary domain object representing an uploaded notice."""
    id: str = Field(description="Unique notice identifier (UUID)")
    filename: str = Field(description="Original PDF filename")
    uploaded_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="UTC timestamp of upload"
    )
    raw_text: str = Field(
        default="", description="Full extracted text from the PDF"
    )
    masked_text: str = Field(
        default="", description="PII-masked version of the extracted text"
    )
    status: NoticeStatus = Field(
        default=NoticeStatus.UPLOADED,
        description="Current workflow status"
    )
    analysis: Optional[NoticeAnalysis] = Field(
        None, description="Populated after LLM analysis"
    )
    draft_response: Optional[DraftResponse] = Field(
        None, description="Populated after LLM drafting"
    )


# ── API request / response schemas ───────────────────────────────────

class UploadResponse(BaseModel):
    id: str
    filename: str
    status: NoticeStatus
    page_count: int
    text_length: int
    message: str


class AnalyseResponse(BaseModel):
    id: str
    status: NoticeStatus
    analysis: NoticeAnalysis


class DraftResponseSchema(BaseModel):
    id: str
    status: NoticeStatus
    draft: DraftResponse


class NoticeListItem(BaseModel):
    id: str
    filename: str
    uploaded_at: datetime
    status: NoticeStatus
    notice_type: Optional[NoticeType] = None
    urgency: Optional[Urgency] = None
    response_deadline: Optional[str] = None


class StatusUpdate(BaseModel):
    status: NoticeStatus


class HealthCheck(BaseModel):
    status: str
    ollama_reachable: bool
    model_available: bool
    version: str
