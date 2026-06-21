from sqlalchemy import Column, String, DateTime, Text, Float, ForeignKey, JSON
from sqlalchemy.orm import relationship
import datetime

from backend.database import Base

class NoticeModel(Base):
    __tablename__ = "notices"

    id = Column(String, primary_key=True, index=True)
    filename = Column(String, nullable=False)
    uploaded_at = Column(DateTime, default=datetime.datetime.utcnow)
    raw_text = Column(Text, nullable=False, default="")
    masked_text = Column(Text, nullable=False, default="")
    status = Column(String, nullable=False, default="uploaded")

    # Relationships
    analysis = relationship("NoticeAnalysisModel", back_populates="notice", uselist=False, cascade="all, delete-orphan")
    draft_response = relationship("DraftResponseModel", back_populates="notice", uselist=False, cascade="all, delete-orphan")


class NoticeAnalysisModel(Base):
    __tablename__ = "notice_analyses"

    id = Column(String, primary_key=True)
    notice_id = Column(String, ForeignKey("notices.id", ondelete="CASCADE"), unique=True)
    
    notice_type = Column(String, nullable=False)
    sections_cited = Column(JSON, nullable=False, default=list)
    assessment_year = Column(String, nullable=True)
    tax_period = Column(String, nullable=True)
    demand_amount = Column(Float, nullable=True)
    issue_date = Column(String, nullable=True)
    response_deadline = Column(String, nullable=True)
    key_issues = Column(JSON, nullable=False, default=list)
    summary = Column(Text, nullable=False)
    urgency = Column(String, nullable=False, default="MEDIUM")

    # Relationships
    notice = relationship("NoticeModel", back_populates="analysis")


class DraftResponseModel(Base):
    __tablename__ = "draft_responses"

    id = Column(String, primary_key=True)
    notice_id = Column(String, ForeignKey("notices.id", ondelete="CASCADE"), unique=True)
    
    response_text = Column(Text, nullable=False)
    points_addressed = Column(JSON, nullable=False, default=list)
    legal_references = Column(JSON, nullable=False, default=list)
    disclaimer = Column(Text, nullable=False)

    # Relationships
    notice = relationship("NoticeModel", back_populates="draft_response")
