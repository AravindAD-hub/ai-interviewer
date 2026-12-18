from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.repositories import get_interview
from app.integrations.beyond_presence import BeyondPresenceAdapter


router = APIRouter(prefix="/api/v1/video", tags=["video"])


@router.post("/sessions")
def create_video_session(payload: dict, db: Session = Depends(get_db)):
    interview_id = payload.get("interview_id")
    if not interview_id or not get_interview(db, interview_id):
        raise HTTPException(404, "Interview not found.")
    return BeyondPresenceAdapter().create_session(interview_id)


@router.post("/sessions/{session_id}/end")
def end_video_session(session_id: str):
    return BeyondPresenceAdapter().end_session(session_id)
