from typing import Any
from pydantic import BaseModel


class ResumeProfile(BaseModel):
    professional_summary: str = ""
    skills: list[str] = []
    work_experience: list[Any] = []
    projects: list[Any] = []
    education: list[Any] = []
    certifications: list[str] = []
    potential_topics: list[str] = []


class ResumeResponse(BaseModel):
    id: str
    candidate_id: str
    status: str
    profile: ResumeProfile | None = None

