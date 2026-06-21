"""
Notice API endpoints.

All routes are prefixed with /api/notices (set in main.py).
"""

from __future__ import annotations

import logging
import shutil
import uuid
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from backend.config import UPLOAD_DIR
from backend.database import get_db
from backend.engine.extractor import extract_text_from_pdf
from backend.engine.gemma import OllamaError, analyse_notice, draft_response
from backend.engine.pii import mask_pii
from backend.models.domain import NoticeModel, NoticeAnalysisModel, DraftResponseModel
from backend.models.schemas import (
    AnalyseResponse,
    DraftResponse,
    DraftResponseSchema,
    Notice,
    NoticeAnalysis,
    NoticeListItem,
    NoticeStatus,
    NoticeType,
    StatusUpdate,
    Urgency,
    UploadResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter()

# ── Helper ────────────────────────────────────────────────────────────

def _get_notice(db: Session, notice_id: str) -> NoticeModel:
    """Retrieve a notice from DB or raise 404."""
    notice = db.query(NoticeModel).filter(NoticeModel.id == notice_id).first()
    if not notice:
        raise HTTPException(status_code=404, detail=f"Notice '{notice_id}' not found.")
    return notice


def _to_pydantic_notice(notice: NoticeModel) -> Notice:
    """Convert SQLAlchemy NoticeModel to Pydantic Notice."""
    analysis = None
    if notice.analysis:
        analysis = NoticeAnalysis(
            notice_type=NoticeType(notice.analysis.notice_type) if notice.analysis.notice_type else NoticeType.UNKNOWN,
            sections_cited=notice.analysis.sections_cited,
            assessment_year=notice.analysis.assessment_year,
            tax_period=notice.analysis.tax_period,
            demand_amount=notice.analysis.demand_amount,
            issue_date=notice.analysis.issue_date,
            response_deadline=notice.analysis.response_deadline,
            key_issues=notice.analysis.key_issues,
            summary=notice.analysis.summary,
            urgency=Urgency(notice.analysis.urgency) if notice.analysis.urgency else Urgency.MEDIUM,
        )
    
    draft = None
    if notice.draft_response:
        draft = DraftResponse(
            response_text=notice.draft_response.response_text,
            points_addressed=notice.draft_response.points_addressed,
            legal_references=notice.draft_response.legal_references,
            disclaimer=notice.draft_response.disclaimer,
        )

    return Notice(
        id=notice.id,
        filename=notice.filename,
        uploaded_at=notice.uploaded_at,
        raw_text=notice.raw_text,
        masked_text=notice.masked_text,
        status=NoticeStatus(notice.status),
        analysis=analysis,
        draft_response=draft
    )

# ── Endpoints ─────────────────────────────────────────────────────────

@router.post("/upload", response_model=UploadResponse, status_code=201)
async def upload_notice(file: UploadFile = File(...), db: Session = Depends(get_db)):
    # ── Validate ──────────────────────────────────────────────────
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are accepted. Please upload a .pdf file.",
        )

    # ── Save to disk ──────────────────────────────────────────────
    notice_id = str(uuid.uuid4())
    notice_dir = UPLOAD_DIR / notice_id
    notice_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = notice_dir / file.filename

    try:
        with open(pdf_path, "wb") as f:
            shutil.copyfileobj(file.file, f)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to save uploaded file: {exc}")

    # ── Extract text ──────────────────────────────────────────────
    try:
        result = extract_text_from_pdf(pdf_path)
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if not result.text.strip():
        logger.warning("No text extracted from %s", file.filename)

    # ── Mask PII ──────────────────────────────────────────────────
    masking = mask_pii(result.text)

    # ── Store notice in DB ──────────────────────────────────────────────
    new_notice = NoticeModel(
        id=notice_id,
        filename=file.filename,
        uploaded_at=datetime.utcnow(),
        raw_text=result.text,
        masked_text=masking.masked_text,
        status=NoticeStatus.UPLOADED.value,
    )
    db.add(new_notice)
    db.commit()
    db.refresh(new_notice)

    return UploadResponse(
        id=notice_id,
        filename=file.filename,
        status=NoticeStatus.UPLOADED,
        page_count=result.page_count,
        text_length=len(result.text),
        message=f"Notice uploaded successfully. {result.page_count} page(s), {len(result.text)} characters extracted.",
    )

@router.post("/{notice_id}/analyse", response_model=AnalyseResponse)
async def analyse_notice_endpoint(notice_id: str, db: Session = Depends(get_db)):
    notice = _get_notice(db, notice_id)

    if not notice.masked_text.strip():
        raise HTTPException(
            status_code=400,
            detail="No text available for analysis. The PDF may be a scanned image.",
        )

    try:
        raw_analysis = analyse_notice(notice.masked_text)
    except OllamaError as exc:
        raise HTTPException(status_code=502, detail=str(exc))

    try:
        notice_type_str = raw_analysis.get("notice_type", "Unknown / Unclassified")
        notice_type = NoticeType.UNKNOWN
        for nt in NoticeType:
            if nt.value.lower() in notice_type_str.lower() or notice_type_str.lower() in nt.value.lower():
                notice_type = nt
                break

        urgency_str = raw_analysis.get("urgency", "MEDIUM").upper()
        try:
            urgency = Urgency(urgency_str)
        except ValueError:
            urgency = Urgency.MEDIUM

        analysis_model = NoticeAnalysisModel(
            id=str(uuid.uuid4()),
            notice_id=notice_id,
            notice_type=notice_type.value,
            sections_cited=raw_analysis.get("sections_cited", []),
            assessment_year=raw_analysis.get("assessment_year"),
            tax_period=raw_analysis.get("tax_period"),
            demand_amount=raw_analysis.get("demand_amount"),
            issue_date=raw_analysis.get("issue_date"),
            response_deadline=raw_analysis.get("response_deadline"),
            key_issues=raw_analysis.get("key_issues", []),
            summary=raw_analysis.get("summary", "Analysis completed."),
            urgency=urgency.value,
        )
    except Exception as exc:
        logger.error("Failed to parse analysis output: %s", exc)
        raise HTTPException(status_code=500, detail=f"Failed to parse analysis output: {exc}")

    if notice.analysis:
        db.delete(notice.analysis)
        
    db.add(analysis_model)
    notice.status = NoticeStatus.ANALYSED.value
    db.commit()

    pydantic_notice = _to_pydantic_notice(notice)
    return AnalyseResponse(
        id=notice_id,
        status=NoticeStatus.ANALYSED,
        analysis=pydantic_notice.analysis,
    )

@router.post("/{notice_id}/draft", response_model=DraftResponseSchema)
async def draft_response_endpoint(notice_id: str, db: Session = Depends(get_db)):
    notice = _get_notice(db, notice_id)

    if NoticeStatus(notice.status) == NoticeStatus.UPLOADED:
        raise HTTPException(
            status_code=400,
            detail="Notice must be analysed before generating a draft.",
        )

    if not notice.analysis:
        raise HTTPException(status_code=400, detail="No analysis found for this notice.")

    pydantic_notice = _to_pydantic_notice(notice)
    analysis_dict = pydantic_notice.analysis.model_dump()

    try:
        raw_draft = draft_response(notice.masked_text, analysis_dict)
    except OllamaError as exc:
        raise HTTPException(status_code=502, detail=str(exc))

    draft_model = DraftResponseModel(
        id=str(uuid.uuid4()),
        notice_id=notice_id,
        response_text=raw_draft.get("response_text", ""),
        points_addressed=raw_draft.get("points_addressed", []),
        legal_references=raw_draft.get("legal_references", []),
        disclaimer=raw_draft.get("disclaimer", ""),
    )

    if notice.draft_response:
        db.delete(notice.draft_response)

    db.add(draft_model)
    notice.status = NoticeStatus.DRAFTED.value
    db.commit()

    return DraftResponseSchema(
        id=notice_id,
        status=NoticeStatus.DRAFTED,
        draft=DraftResponse(
            response_text=draft_model.response_text,
            points_addressed=draft_model.points_addressed,
            legal_references=draft_model.legal_references,
            disclaimer=draft_model.disclaimer,
        )
    )

@router.get("/{notice_id}", response_model=Notice)
async def get_notice(notice_id: str, db: Session = Depends(get_db)):
    notice = _get_notice(db, notice_id)
    return _to_pydantic_notice(notice)

@router.get("/", response_model=list[NoticeListItem])
async def list_notices(db: Session = Depends(get_db)):
    notices = db.query(NoticeModel).order_by(NoticeModel.uploaded_at.desc()).all()
    items = []
    for notice in notices:
        items.append(
            NoticeListItem(
                id=notice.id,
                filename=notice.filename,
                uploaded_at=notice.uploaded_at,
                status=NoticeStatus(notice.status),
                notice_type=NoticeType(notice.analysis.notice_type) if notice.analysis and notice.analysis.notice_type else None,
                urgency=Urgency(notice.analysis.urgency) if notice.analysis and notice.analysis.urgency else None,
                response_deadline=notice.analysis.response_deadline if notice.analysis else None,
            )
        )
    return items

@router.patch("/{notice_id}/status", response_model=Notice)
async def update_status(notice_id: str, body: StatusUpdate, db: Session = Depends(get_db)):
    notice = _get_notice(db, notice_id)
    current_status = NoticeStatus(notice.status)

    valid_transitions = {
        NoticeStatus.UPLOADED: {NoticeStatus.ANALYSED},
        NoticeStatus.ANALYSED: {NoticeStatus.DRAFTED, NoticeStatus.REVIEWED},
        NoticeStatus.DRAFTED: {NoticeStatus.REVIEWED},
        NoticeStatus.REVIEWED: {NoticeStatus.APPROVED},
        NoticeStatus.APPROVED: set(),
    }

    allowed = valid_transitions.get(current_status, set())
    if body.status not in allowed:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot transition from '{current_status.value}' to '{body.status.value}'.",
        )

    notice.status = body.status.value
    db.commit()
    return _to_pydantic_notice(notice)

@router.delete("/{notice_id}", status_code=204)
async def delete_notice(notice_id: str, db: Session = Depends(get_db)):
    notice = _get_notice(db, notice_id)
    notice_dir = UPLOAD_DIR / notice_id
    if notice_dir.exists():
        shutil.rmtree(notice_dir, ignore_errors=True)
    db.delete(notice)
    db.commit()
