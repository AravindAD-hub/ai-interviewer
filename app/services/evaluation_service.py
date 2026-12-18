import json
from pathlib import Path
from app.integrations.groq_client import GroqClient
from app.schemas.evaluation import EvaluationOutput


def evaluate(role: str, profile: dict, plan: list, transcript: list) -> EvaluationOutput:
    system = Path("app/prompts/evaluation.txt").read_text(encoding="utf-8")
    groq = GroqClient()
    data = groq.complete_json(
        system,
        json.dumps({
            "target_role": role,
            "resume_profile": profile,
            "question_plan": plan,
            "transcript": transcript,
        }),
    )
    return EvaluationOutput.model_validate(data)
