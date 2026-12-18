from pydantic import BaseModel, Field, field_validator


class CandidateCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    target_role: str = Field(min_length=1, max_length=200)

    @field_validator("name", "target_role")
    @classmethod
    def not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Value cannot be blank.")
        return value


class CandidateResponse(BaseModel):
    id: str
    name: str
    target_role: str

