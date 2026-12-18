from datetime import datetime
from sqlalchemy import Column, DateTime, String, Text
from app.db.database import Base


class Candidate(Base):
    __tablename__ = "candidates"

    id = Column(String, primary_key=True)
    name = Column(String(80), nullable=False)
    target_role = Column(String(200), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
