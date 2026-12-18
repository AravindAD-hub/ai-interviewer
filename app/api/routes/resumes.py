from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import new_id, safe_upload_path
from app.db.database import get_db
from app.db.repositories import get_candidate, get_resume
from app.models.resume import Resume
from app.schemas.resume import ResumeProfile, ResumeResponse
from app.services.pdf_service import extract_pdf_text, validate_pdf_signature
from app.services.resume_service import extract_profile


router = APIRouter(prefix="/api/v1/resumes", tags=["resumes"])


def fallback_profile(text: str) -> ResumeProfile:
    words = [word for word in text.replace("\n", " ").split(" ") if len(word) > 3]
    skills = list(dict.fromkeys(word.strip(".,;:()") for word in words if word[:1].isupper()))[:12]
    summary = " ".join(text.split()[:55])
    if not summary:
        summary = "Resume text is available for interview preparation."
    return ResumeProfile(
        professional_summary=summary,
        skills=skills,
        work_experience=[],
        projects=[],
        education=[],
        certifications=[],
        potential_topics=skills[:5],
    )


@router.post("", response_model=ResumeResponse)
async def upload_resume(
    candidate_id: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if not get_candidate(db, candidate_id):
        raise HTTPException(404, "Candidate not found.")
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Invalid PDF: a .pdf file is required.")
    if file.content_type not in ("application/pdf", "application/x-pdf"):
        raise HTTPException(400, "Invalid PDF MIME type.")
    content = await file.read()
    if not content:
        raise HTTPException(400, "The uploaded PDF is empty.")
    if len(content) > settings.max_resume_size_mb * 1024 * 1024:
        raise HTTPException(400, f"PDF exceeds the {settings.max_resume_size_mb} MB size limit.")
    if not validate_pdf_signature(content):
        raise HTTPException(400, "The file is not a valid PDF.")
    try:
        text = extract_pdf_text(content)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except Exception as exc:
        raise HTTPException(400, "The PDF could not be read. Upload a valid text-based PDF.") from exc

    resume_id = new_id("resume")
    _, path = safe_upload_path(file.filename)
    path.write_bytes(content)
    resume = Resume(
        id=resume_id,
        candidate_id=candidate_id,
        file_path=str(path),
        extracted_text=text,
        status="processing",
    )
    db.add(resume)
    db.commit()
    try:
        profile = extract_profile(text)
    except Exception:
        profile = fallback_profile(text)
    resume.profile_json = profile.model_dump()
    resume.status = "processed"
    db.commit()
    db.refresh(resume)
    return ResumeResponse(id=resume.id, candidate_id=resume.candidate_id, status=resume.status, profile=profile)


@router.get("/{resume_id}", response_model=ResumeResponse)
def get_resume_status(resume_id: str, db: Session = Depends(get_db)):
    resume = get_resume(db, resume_id)
    if not resume:
        raise HTTPException(404, "Resume not found.")
    profile = ResumeProfile.model_validate(resume.profile_json) if resume.profile_json else None
    return ResumeResponse(id=resume.id, candidate_id=resume.candidate_id, status=resume.status, profile=profile)
