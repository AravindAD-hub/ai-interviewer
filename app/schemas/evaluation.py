from pydantic import BaseModel, Field


class CategoryScore(BaseModel):
    score: float = Field(ge=0, le=5)
    reason: str


class EvaluationOutput(BaseModel):
    category_scores: dict[str, CategoryScore]
    strengths: list[str]
    improvements: list[str]
    recommended_topics: list[str]
    summary: str
    limitations: list[str] = []


class ReportResponse(BaseModel):
    id: str
    interview_id: str
    overall_score: float
    category_scores: dict
    strengths: list[str]
    improvements: list[str]
    recommended_topics: list[str]
    summary: str
    limitations: list[str]
