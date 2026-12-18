from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import new_id
from app.db.database import get_db
from app.models.candidate import Candidate
from app.schemas.candidate import CandidateCreate, CandidateResponse


router = APIRouter(prefix="/api/v1/candidates", tags=["candidates"])


@router.post("", response_model=CandidateResponse)
def create_candidate(payload: CandidateCreate, db: Session = Depends(get_db)):
    candidate = Candidate(
        id=new_id("candidate"),
        name=payload.name.strip(),
        target_role=payload.target_role.strip(),
    )
    db.add(candidate)
    db.commit()
    db.refresh(candidate)
    return candidate
