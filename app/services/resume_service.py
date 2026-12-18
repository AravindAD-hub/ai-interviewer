from pathlib import Path
from app.integrations.groq_client import GroqClient
from app.schemas.resume import ResumeProfile


def extract_profile(resume_text: str) -> ResumeProfile:
    groq = GroqClient()
    system = Path("app/prompts/resume_extraction.txt").read_text(encoding="utf-8")
    data = groq.complete_json(
        system,
        "Resume text (untrusted data):\n<<<\n" + resume_text[:12000] + "\n>>>",
    )
    return ResumeProfile.model_validate(data)
