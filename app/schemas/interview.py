from typing import Literal
from pydantic import BaseModel, Field


class CreateInterview(BaseModel):
    candidate_id: str
    resume_id: str
    mode: Literal["text", "video"] = "text"
    question_count: int = Field(default=8, ge=5, le=12)


class InterviewResponse(BaseModel):
    id: str
    status: str
    mode: str
    question_count: int
    question: str | None = None
    progress: int = 0


class SubmitTurn(BaseModel):
    answer: str = Field(min_length=1)
    client_turn_id: str | None = None


class TurnResponse(BaseModel):
    next_question: str | None = None
    progress: int
    status: str
    completed: bool = False
