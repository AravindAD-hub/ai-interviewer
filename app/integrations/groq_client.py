import json
from groq import Groq

from app.core.config import settings


class GroqClient:
    def __init__(self):
        self.client = Groq(api_key=settings.groq_api_key) if settings.groq_api_key else None

    def complete_json(self, system_prompt: str, user_prompt: str, temperature: float = 0.2) -> dict:
        if not self.client:
            raise RuntimeError("Groq is not configured. Add GROQ_API_KEY to your .env file.")
        response = self.client.chat.completions.create(
            model=settings.groq_model,
            temperature=temperature,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        content = response.choices[0].message.content
        return json.loads(content)

    def complete_text(self, system_prompt: str, user_prompt: str, temperature: float = 0.3) -> str:
        if not self.client:
            raise RuntimeError("Groq is not configured. Add GROQ_API_KEY to your .env file.")
        response = self.client.chat.completions.create(
            model=settings.groq_model,
            temperature=temperature,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        return response.choices[0].message.content.strip()
