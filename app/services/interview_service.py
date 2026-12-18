import json
from pathlib import Path
from app.integrations.groq_client import GroqClient


def generate_plan(role: str, profile: dict, count: int) -> list[dict]:
    prompt_path = Path("app/prompts/interview_plan.txt")
    system = prompt_path.read_text(encoding="utf-8")
    groq = GroqClient()
    data = groq.complete_json(
        system,
        json.dumps({"target_role": role, "resume_profile": profile, "question_count": count}),
    )
    questions = data.get("questions", [])
    if not isinstance(questions, list) or len(questions) < count:
        raise RuntimeError("The interview plan did not contain enough valid questions.")
    return questions[:count]


def generate_next_question(role: str, plan: list, transcript: list, candidate_answer: str) -> str:
    system = Path("app/prompts/interviewer.txt").read_text(encoding="utf-8")
    groq = GroqClient()
    recent = transcript[-12:]
    result = groq.complete_text(
        system,
        json.dumps({
            "target_role": role,
            "interview_plan": plan,
            "conversation_history": recent,
            "latest_answer": candidate_answer,
            "instruction": "Ask exactly one concise primary question or useful follow-up.",
        }),
    )
    return result
