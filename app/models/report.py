from datetime import datetime
from sqlalchemy import Column, DateTime, Float, ForeignKey, JSON, String, Text
from app.db.database import Base


class EvaluationReport(Base):
    __tablename__ = "evaluation_reports"

    id = Column(String, primary_key=True)
    interview_id = Column(String, ForeignKey("interviews.id"), nullable=False)
    overall_score = Column(Float, nullable=False)
    category_scores_json = Column(JSON, nullable=False)
    strengths_json = Column(JSON, nullable=False)
    improvements_json = Column(JSON, nullable=False)
    recommended_topics_json = Column(JSON, nullable=False)
    summary = Column(Text, nullable=False)
    limitations_json = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
