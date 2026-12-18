from app.services.pdf_service import validate_pdf_signature
from app.schemas.resume import ResumeProfile


def test_pdf_signature_validation():
    assert validate_pdf_signature(b"%PDF-1.7\n")
    assert not validate_pdf_signature(b"not a pdf")


def test_resume_profile_schema():
    profile = ResumeProfile.model_validate({"skills": ["Python"], "professional_summary": "Developer"})
    assert profile.skills == ["Python"]
