import hashlib
import secrets

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.core.security import new_id
from app.db.database import get_db
from app.models.account import Account, AccountSession
from app.models.candidate import Candidate
from app.models.resume import Resume
from app.schemas.auth import AuthResponse, LoginRequest, SignUpRequest


router = APIRouter(prefix="/api/v1/auth", tags=["authentication"])


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120000)
    return f"{salt}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, expected = stored.split("$", 1)
    except ValueError:
        return False
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), 120000
    ).hex() == expected


def account_response(account: Account) -> dict:
    return {"id": account.id, "name": account.name, "email": account.email}


def create_session(db: Session, account: Account) -> str:
    token = secrets.token_urlsafe(32)
    db.add(AccountSession(token=token, account_id=account.id))
    db.commit()
    return token


def get_account(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> Account:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Please sign in to continue.")
    token = authorization.removeprefix("Bearer ").strip()
    session = db.query(AccountSession).filter(AccountSession.token == token).first()
    if not session:
        raise HTTPException(status_code=401, detail="Your session is invalid or has expired.")
    account = db.query(Account).filter(Account.id == session.account_id).first()
    if not account:
        raise HTTPException(status_code=401, detail="Account not found.")
    return account


@router.post("/signup", response_model=AuthResponse)
def signup(payload: SignUpRequest, db: Session = Depends(get_db)):
    email = payload.email.lower()
    if db.query(Account).filter(Account.email == email).first():
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    account = Account(
        id=new_id("account"),
        name=payload.name,
        email=email,
        password_hash=hash_password(payload.password),
    )
    db.add(account)
    db.commit()
    db.refresh(account)
    token = create_session(db, account)
    return AuthResponse(token=token, account=account_response(account))


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    account = db.query(Account).filter(Account.email == payload.email.lower()).first()
    if not account or not verify_password(payload.password, account.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password.")
    token = create_session(db, account)
    return AuthResponse(token=token, account=account_response(account))


@router.get("/me")
def me(account: Account = Depends(get_account)):
    return account_response(account)


@router.post("/logout")
def logout(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    if authorization and authorization.startswith("Bearer "):
        token = authorization.removeprefix("Bearer ").strip()
        db.query(AccountSession).filter(AccountSession.token == token).delete()
        db.commit()
    return {"logged_out": True}


@router.post("/demo")
def demo(db: Session = Depends(get_db)):
    account = db.query(Account).filter(Account.email == "demo@aiinterviewer.local").first()
    if not account:
        account = Account(
            id=new_id("account"),
            name="Demo Candidate",
            email="demo@aiinterviewer.local",
            password_hash=hash_password(secrets.token_urlsafe(32)),
        )
        db.add(account)
        db.commit()
        db.refresh(account)

    candidate = Candidate(
        id=new_id("candidate"),
        name="Demo Candidate",
        target_role="Python Developer",
    )
    db.add(candidate)
    db.commit()
    db.refresh(candidate)

    resume = Resume(
        id=new_id("resume"),
        candidate_id=candidate.id,
        extracted_text="Experienced Python developer with FastAPI, SQL, Django, REST APIs, and project experience.",
        profile_json={
            "professional_summary": "Python developer familiar with FastAPI, REST APIs, SQL, Django, and backend development.",
            "skills": ["Python", "FastAPI", "SQL", "Django", "REST APIs"],
            "work_experience": [],
            "projects": [{"name": "Backend application"}],
            "education": [],
            "certifications": [],
            "potential_topics": ["FastAPI", "SQL", "API design", "Python fundamentals"],
        },
        status="processed",
    )
    db.add(resume)
    db.commit()

    token = create_session(db, account)
    return {
        "token": token,
        "account": account_response(account),
        "candidate_id": candidate.id,
        "resume_id": resume.id,
    }
