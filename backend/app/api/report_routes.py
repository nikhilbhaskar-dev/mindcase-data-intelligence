from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.db_models import IntelligenceReport
from app.models.schemas import (
    IntelligenceReportOut,
    ReportGenerateRequest,
    ReportHistoryResponse,
)
from app.services.report_synthesizer import generate_executive_report

router = APIRouter(prefix="/api/reports", tags=["Executive Reports"])


@router.post("/generate", response_model=IntelligenceReportOut)
def create_ai_report(
    payload: ReportGenerateRequest = ReportGenerateRequest(),
    db: Session = Depends(get_db),
) -> IntelligenceReportOut:
    """Generate and persist a new structured AI executive intelligence report."""
    report = generate_executive_report(
        db=db,
        category=payload.category,
        focus=payload.focus,
    )
    return IntelligenceReportOut.model_validate(report)


@router.get("/history", response_model=ReportHistoryResponse)
def get_report_history(
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
) -> ReportHistoryResponse:
    """Return previously generated AI executive reports ordered newest first."""
    reports = (
        db.query(IntelligenceReport)
        .order_by(IntelligenceReport.created_at.desc(), IntelligenceReport.id.desc())
        .limit(limit)
        .all()
    )
    return ReportHistoryResponse(
        reports=[IntelligenceReportOut.model_validate(r) for r in reports]
    )
