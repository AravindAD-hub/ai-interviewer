from sqlalchemy.orm import Session
from app.models.candidate import Candidate
from app.models.resume import Resume
from app.models.interview import Interview, InterviewTurn
from app.models.report import EvaluationReport


def get_candidate(db: Session, candidate_id: str):
    return db.query(Candidate).filter(Candidate.id == candidate_id).first()


def get_resume(db: Session, resume_id: str):
    return db.query(Resume).filter(Resume.id == resume_id).first()


def get_interview(db: Session, interview_id: str):
    return db.query(Interview).filter(Interview.id == interview_id).first()


def get_report(db: Session, interview_id: str):
    return db.query(EvaluationReport).filter(EvaluationReport.interview_id == interview_id).first()
