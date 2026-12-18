from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.repositories import get_interview, get_report
from app.schemas.evaluation import ReportResponse


router = APIRouter(prefix="/api/v1/interviews", tags=["reports"])


@router.get("/{interview_id}/report", response_model=ReportResponse)
def get_report_endpoint(interview_id: str, db: Session = Depends(get_db)):
    interview = get_interview(db, interview_id)
    if not interview:
        raise HTTPException(404, "Interview not found.")
    if interview.status not in ("evaluated", "completed"):
        raise HTTPException(409, "The interview report is not ready.")
    report = get_report(db, interview_id)
    if not report:
        raise HTTPException(404, "Report not found.")
    return ReportResponse(
        id=report.id,
        interview_id=report.interview_id,
        overall_score=report.overall_score,
        category_scores=report.category_scores_json,
        strengths=report.strengths_json,
        improvements=report.improvements_json,
        recommended_topics=report.recommended_topics_json,
        summary=report.summary,
        limitations=report.limitations_json,
    )
