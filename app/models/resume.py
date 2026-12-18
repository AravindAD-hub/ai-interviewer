from datetime import datetime
from sqlalchemy import Column, DateTime, ForeignKey, String, Text, JSON
from app.db.database import Base


class Resume(Base):
    __tablename__ = "resumes"

    id = Column(String, primary_key=True)
    candidate_id = Column(String, ForeignKey("candidates.id"), nullable=False)
    file_path = Column(String)
    extracted_text = Column(Text)
    profile_json = Column(JSON)
    status = Column(String, default="uploaded", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
