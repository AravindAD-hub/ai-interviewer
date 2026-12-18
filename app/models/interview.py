from datetime import datetime
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, JSON
from app.db.database import Base


class Interview(Base):
    __tablename__ = "interviews"

    id = Column(String, primary_key=True)
    candidate_id = Column(String, ForeignKey("candidates.id"), nullable=False)
    resume_id = Column(String, ForeignKey("resumes.id"), nullable=False)
    mode = Column(String, nullable=False)
    status = Column(String, default="created", nullable=False)
    question_plan_json = Column(JSON, default=list)
    question_count = Column(Integer, nullable=False)
    started_at = Column(DateTime)
    ended_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class InterviewTurn(Base):
    __tablename__ = "interview_turns"

    id = Column(String, primary_key=True)
    interview_id = Column(String, ForeignKey("interviews.id"), nullable=False)
    turn_number = Column(Integer, nullable=False)
    speaker = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    question_category = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
