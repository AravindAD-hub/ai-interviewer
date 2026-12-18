import hashlib
import secrets
from datetime import datetime
from io import BytesIO

import streamlit as st


st.set_page_config(
    page_title="AI Interviewer",
    page_icon="AI",
    layout="wide",
    initial_sidebar_state="collapsed",
)

try:
    for key in (
        "GROQ_API_KEY",
        "GROQ_MODEL",
        "BEYOND_PRESENCE_API_KEY",
        "BEYOND_PRESENCE_API_URL",
        "DATABASE_URL",
        "MAX_RESUME_SIZE_MB",
        "SESSION_RETENTION_DAYS",
    ):
        if key in st.secrets and key not in __import__("os").environ:
            __import__("os").environ[key] = str(st.secrets[key])
except Exception:
    pass

from sqlalchemy.orm import Session

from app.core.security import new_id
from app.db.database import Base, SessionLocal, engine
from app.models.account import Account, AccountSession
from app.models.candidate import Candidate
from app.models.interview import Interview, InterviewTurn
from app.models.report import EvaluationReport
from app.models.resume import Resume
from app.services.evaluation_service import evaluate
from app.services.interview_service import generate_next_question, generate_plan
from app.services.pdf_service import extract_pdf_text, validate_pdf_signature
from app.services.resume_service import extract_profile
from app.services.scoring_service import calculate_weighted_score


Base.metadata.create_all(bind=engine)

CSS = """
<style>
:root {
  --ink:#101827; --cloud:#f7f8fa; --surface:#fff; --slate:#697386;
  --indigo:#6558d3; --indigo-hover:#5145b8; --border:#e7eaf0;
  --success:#27845b; --error:#c44d4d;
}
.stApp { background: var(--cloud); color: var(--ink); }
header[data-testid="stHeader"] { background: var(--cloud); }
.block-container { max-width: 1180px; padding-top: 2rem; }
.hero-title { font-family: Georgia, serif; font-size: clamp(44px, 6vw, 72px); line-height: 1.02; letter-spacing:-0.04em; }
.hero-title span { color: var(--indigo); }
.card { background:var(--surface); border:1px solid var(--border); border-radius:16px; padding:24px; }
.muted { color:var(--slate); }
.brand { display:flex; align-items:center; gap:10px; font-weight:800; margin-bottom:32px; }
.brand-badge { width:38px; height:38px; border-radius:10px; background:var(--indigo); color:white; display:grid; place-items:center; }
.chat-row { display:flex; margin:8px 0; }
.chat-row.user { justify-content:flex-end; }
.bubble { max-width:78%; padding:12px 14px; border-radius:12px; line-height:1.5; }
.chat-row.bot .bubble { background:white; border:1px solid var(--border); }
.chat-row.user .bubble { background:var(--indigo); color:white; }
.kicker { color:var(--indigo); font-size:12px; font-weight:800; letter-spacing:.14em; }
div[data-testid="stButton"] button, div[data-testid="stFormSubmitButton"] button {
  min-height:44px; border-radius:10px;
}
div[data-testid="stButton"] button[kind="primary"],
div[data-testid="stFormSubmitButton"] button[kind="primary"] {
  background:var(--indigo); border-color:var(--indigo); color:white;
}
.chat-float { position:fixed; right:24px; bottom:24px; z-index:1000; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 120000)
    return f"{salt}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, expected = stored.split("$", 1)
    except ValueError:
        return False
    actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 120000).hex()
    return actual == expected


def create_session(db: Session, account: Account) -> str:
    token = secrets.token_urlsafe(32)
    db.add(AccountSession(token=token, account_id=account.id))
    db.commit()
    return token


def init_state():
    defaults = {
        "page": "landing",
        "account": None,
        "candidate": None,
        "resume": None,
        "interview": None,
        "messages": [],
        "luffy_open": False,
        "demo_started": False,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


init_state()


def brand():
    st.markdown('<div class="brand"><span class="brand-badge">AI</span><span>AI Interviewer</span></div>', unsafe_allow_html=True)


def fallback_profile(text: str) -> dict:
    words = [word.strip(".,;:()") for word in text.split() if len(word.strip(".,;:()")) > 3]
    skills = list(dict.fromkeys(word for word in words if word[:1].isupper()))[:12]
    return {
        "professional_summary": " ".join(text.split()[:55]),
        "skills": skills,
        "work_experience": [],
        "projects": [],
        "education": [],
        "certifications": [],
        "potential_topics": skills[:5],
    }


def fallback_plan(role: str, count: int) -> list[dict]:
    templates = [
        ("Tell me briefly about your background and why you are interested in this role.", "introduction"),
        ("Which project or work experience best demonstrates your fit for this role?", "resume"),
        ("Walk me through one meaningful technical or professional decision you made.", "projects"),
        ("What are the core skills or concepts required for this role?", "role"),
        ("Describe a difficult problem you faced and how you approached it.", "problem_solving"),
        ("Tell me about a time feedback or a new requirement changed your approach.", "behavioural"),
        ("How do you evaluate trade-offs when options are uncertain?", "problem_solving"),
        ("What would you want to learn first in this role?", "adaptability"),
    ]
    return [{"question": text.format(role=role), "category": category} for text, category in templates[:count]]


def fallback_evaluation(answer_count: int) -> dict:
    limited = answer_count < 3
    categories = ("role_knowledge", "problem_solving", "communication", "practical_experience", "adaptability")
    return {
        "category_scores": {
            key: {
                "score": 2.5 if limited else 3.0,
                "reason": "Limited answer evidence was available." if limited else "Based on the submitted interview evidence.",
            }
            for key in categories
        },
        "strengths": ["The candidate participated and shared a perspective."],
        "improvements": ["Provide specific examples.", "Explain trade-offs and decisions more clearly."],
        "recommended_topics": ["Role fundamentals", "Behavioural interview examples", "Problem-solving frameworks"],
        "summary": "This interview has preliminary practice feedback.",
        "limitations": ["The evaluation is limited because too few answers were submitted."],
    }


def luffy_answer(message: str) -> str:
    text = message.lower()
    if any(term in text for term in ("your name", "who are you", "what is your name")):
        return "Hi, my name is Luffy! 😊 I can help with sign up, log in, the demo, resume upload, interview modes, and reports."
    if any(term in text for term in ("sign up", "signup", "create account", "register")):
        return "Select Sign up, enter your name, email, and a password of at least 8 characters, then create your account."
    if any(term in text for term in ("log in", "login", "sign in", "password", "forgot")):
        return "Use the same email and password you registered with. I cannot reveal or recover another user's password."
    if any(term in text for term in ("demo", "one click", "hr")):
        return "Choose Try Demo for a ready-made interview account and candidate profile. No sign-up is required."
    if any(term in text for term in ("resume", "pdf", "upload")):
        return "Upload a text-based PDF smaller than 5 MB. The app extracts a profile for you to review before the interview."
    if any(term in text for term in ("camera", "microphone", "video")):
        return "Video mode asks for browser camera permission. Streamlit's camera control is used; text mode remains the fallback."
    if any(term in text for term in ("report", "score", "feedback")):
        return "The report includes an overall score, category breakdown, strengths, improvement areas, study topics, and a summary."
    return "I can help with sign up, log in, demo access, resume upload, interview modes, and reports. What would you like to know?"


def show_luffy():
    with st.sidebar:
        st.markdown("### 🤖 Luffy")
        st.caption("AI Interviewer help assistant")
        if "luffy_messages" not in st.session_state:
            st.session_state.luffy_messages = [
                {"role": "assistant", "text": "Hi! 👋 I can help with sign up, log in, the demo, resumes, and reports."}
            ]
        for message in st.session_state.luffy_messages:
            if message["role"] == "assistant":
                st.chat_message("assistant").write(message["text"])
            else:
                st.chat_message("user").write(message["text"])
        question = st.chat_input("Ask Luffy")
        if question:
            st.session_state.luffy_messages.append({"role": "user", "text": question})
            st.session_state.luffy_messages.append({"role": "assistant", "text": luffy_answer(question)})
            st.rerun()


show_luffy()


def top_navigation():
    cols = st.columns([5, 1, 1, 1])
    with cols[1]:
        if st.button("Try Demo", use_container_width=True, key="nav_try_demo"):
            start_demo()
    with cols[2]:
        if st.button("Log in", use_container_width=True, key="nav_login"):
            st.session_state.page = "login"
            st.rerun()
    with cols[3]:
        if st.button("Sign up", use_container_width=True, type="primary", key="nav_signup"):
            st.session_state.page = "signup"
            st.rerun()


def start_demo():
    db = SessionLocal()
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
        extracted_text="Python developer familiar with FastAPI, SQL, Django, REST APIs, and backend projects.",
        profile_json={
            "professional_summary": "Python developer familiar with FastAPI, SQL, Django, REST APIs, and backend development.",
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
    st.session_state.account = {"id": account.id, "name": account.name, "email": account.email}
    st.session_state.candidate = {
        "id": candidate.id,
        "name": candidate.name,
        "target_role": candidate.target_role,
    }
    st.session_state.resume = {"id": resume.id, "profile": resume.profile_json}
    st.session_state.page = "mode"
    st.session_state.demo_started = True
    db.close()
    st.rerun()


if st.session_state.account:
    top_navigation()


page = st.session_state.page

if page == "landing":
    brand()
    top_navigation()
    left, right = st.columns([1.1, 0.9], gap="large")
    with left:
        st.markdown('<p class="kicker">PERSONAL INTERVIEW PREPARATION</p>', unsafe_allow_html=True)
        st.markdown('<h1 class="hero-title">Your next interview deserves <span>better preparation.</span></h1>', unsafe_allow_html=True)
        st.write("Meet your personal AI interviewer. Practise with questions tailored to your resume, receive meaningful feedback, and walk into your next interview with confidence.")
        c1, c2, c3 = st.columns(3)
        with c1:
            if st.button("Start your interview", type="primary", use_container_width=True, key="landing_start"):
                st.session_state.page = "signup" if not st.session_state.account else "candidate"
                st.rerun()
        with c2:
            if st.button("Try Demo", use_container_width=True, key="landing_try_demo"):
                start_demo()
        with c3:
            if st.button("How it works", use_container_width=True, key="landing_how"):
                st.session_state.page = "landing"
    with right:
        st.markdown('<div class="card"><span class="kicker">INTERVIEW IN PROGRESS</span><h3>Current question</h3><p>Tell me about a project where you had to make an important technical decision.</p><hr><p class="muted">Illustrative preview</p></div>', unsafe_allow_html=True)

elif page == "signup":
    brand()
    st.markdown('<div style="max-width:520px;margin:4rem auto"><div class="card">', unsafe_allow_html=True)
    st.markdown('<p class="kicker">CREATE YOUR ACCOUNT</p><h1>Start preparing with purpose.</h1>', unsafe_allow_html=True)
    with st.form("signup"):
        name = st.text_input("Full name", max_chars=80)
        email = st.text_input("Email address")
        password = st.text_input("Password", type="password", help="At least 8 characters")
        submitted = st.form_submit_button("Create account", type="primary", use_container_width=True)
    if submitted:
        if not name.strip():
            st.error("Enter your name.")
        elif "@" not in email or "." not in email:
            st.error("Enter a valid email address.")
        elif len(password) < 8:
            st.error("Password must contain at least 8 characters.")
        else:
            db = SessionLocal()
            email = email.strip().lower()
            existing = db.query(Account).filter(Account.email == email).first()
            if existing:
                st.error("An account with this email already exists.")
            else:
                account = Account(
                    id=new_id("account"),
                    name=name.strip(),
                    email=email,
                    password_hash=hash_password(password),
                )
                db.add(account)
                db.commit()
                db.refresh(account)
                st.session_state.account = {"id": account.id, "name": account.name, "email": account.email}
                st.session_state.page = "candidate"
                st.success("Account created.")
                db.close()
                st.rerun()
    st.divider()
    if st.button("Continue with demo", use_container_width=True, key="signup_demo"):
        start_demo()
    st.write("Already have an account?")
    if st.button("Log in", key="signup_login"):
        st.session_state.page = "login"
        st.rerun()
    st.markdown("</div></div>", unsafe_allow_html=True)

elif page == "login":
    brand()
    st.markdown('<div style="max-width:520px;margin:4rem auto"><div class="card">', unsafe_allow_html=True)
    st.markdown('<p class="kicker">WELCOME BACK</p><h1>Log in to continue.</h1>', unsafe_allow_html=True)
    with st.form("login"):
        email = st.text_input("Email address")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Log in", type="primary", use_container_width=True)
    if submitted:
        db = SessionLocal()
        account = db.query(Account).filter(Account.email == email.strip().lower()).first()
        db.close()
        if not account or not verify_password(password, account.password_hash):
            st.error("Incorrect email or password.")
        else:
            st.session_state.account = {"id": account.id, "name": account.name, "email": account.email}
            st.session_state.page = "candidate"
            st.success("Logged in.")
            st.rerun()
    st.divider()
    if st.button("Continue with demo", use_container_width=True, key="login_demo"):
        start_demo()
    st.write("New to AI Interviewer?")
    if st.button("Create an account", key="login_signup"):
        st.session_state.page = "signup"
        st.rerun()
    st.markdown("</div></div>", unsafe_allow_html=True)

elif page == "candidate":
    brand()
    st.markdown('<p class="kicker">YOUR PROFILE</p><h1>Let’s get to know you.</h1>', unsafe_allow_html=True)
    with st.form("candidate"):
        name = st.text_input("Full name", max_chars=80)
        role = st.text_input("Target role", placeholder="Python Developer")
        submitted = st.form_submit_button("Continue", type="primary")
    if submitted:
        if not name.strip() or not role.strip():
            st.error("Enter both your name and target role.")
        else:
            db = SessionLocal()
            candidate = Candidate(
                id=new_id("candidate"),
                name=name.strip(),
                target_role=role.strip(),
            )
            db.add(candidate)
            db.commit()
            db.refresh(candidate)
            st.session_state.candidate = {"id": candidate.id, "name": candidate.name, "target_role": candidate.target_role}
            db.close()
            st.session_state.page = "resume"
            st.rerun()

elif page == "resume":
    brand()
    st.markdown('<p class="kicker">YOUR EXPERIENCE</p><h1>Let’s understand your experience.</h1>', unsafe_allow_html=True)
    uploaded = st.file_uploader("Upload a PDF resume", type=["pdf"])
    if uploaded:
        content = uploaded.read()
        st.write(f"**{uploaded.name}** · {len(content) / 1024:.1f} KB")
        if st.button("Process resume", type="primary", key="process_resume"):
            if not validate_pdf_signature(content):
                st.error("The file is not a valid PDF.")
            elif len(content) > 5 * 1024 * 1024:
                st.error("PDF exceeds the 5 MB size limit.")
            else:
                try:
                    text = extract_pdf_text(content)
                    try:
                        profile = extract_profile(text).model_dump()
                    except Exception:
                        profile = fallback_profile(text)
                    db = SessionLocal()
                    resume = Resume(
                        id=new_id("resume"),
                        candidate_id=st.session_state.candidate["id"],
                        extracted_text=text,
                        profile_json=profile,
                        status="processed",
                    )
                    db.add(resume)
                    db.commit()
                    db.refresh(resume)
                    st.session_state.resume = {"id": resume.id, "profile": profile}
                    db.close()
                    st.success("Resume processed.")
                    st.rerun()
                except ValueError as error:
                    st.error(str(error))
                except Exception:
                    st.error("The PDF could not be read. Upload a valid text-based PDF.")
    if st.session_state.resume:
        profile = st.session_state.resume["profile"]
        st.markdown('<div class="card"><h2>Your experience, understood.</h2>', unsafe_allow_html=True)
        st.write(profile.get("professional_summary", ""))
        st.write("**Skills**")
        st.write(", ".join(profile.get("skills", [])) or "No skills extracted.")
        st.markdown("</div>", unsafe_allow_html=True)
        if st.button("Confirm and continue", type="primary", key="confirm_resume"):
            st.session_state.page = "mode"
            st.rerun()

elif page == "mode":
    brand()
    st.markdown('<p class="kicker">INTERVIEW EXPERIENCE</p><h1>Choose how you want to practise.</h1>', unsafe_allow_html=True)
    text_selected = st.radio(
        "Interview mode",
        ["Text interview", "Video interview"],
        horizontal=True,
        label_visibility="collapsed",
    )
    question_count = st.selectbox("Interview length", [5, 8, 10, 12], index=1)
    if text_selected == "Video interview":
        st.info("Text mode is the reliable interview mode. Use Streamlit camera capture only if you need to verify camera availability.")
        camera_image = st.camera_input("Optional camera preview")
    if st.button("Continue to interview", type="primary", key="continue_interview"):
        db = SessionLocal()
        candidate = db.query(Candidate).filter(Candidate.id == st.session_state.candidate["id"]).first()
        resume = db.query(Resume).filter(Resume.id == st.session_state.resume["id"]).first()
        mode = "video" if text_selected == "Video interview" else "text"
        interview = Interview(
            id=new_id("interview"),
            candidate_id=candidate.id,
            resume_id=resume.id,
            mode=mode,
            status="resume_processed",
            question_count=question_count,
        )
        db.add(interview)
        db.commit()
        db.refresh(interview)
        profile = resume.profile_json or {}
        try:
            plan = generate_plan(candidate.target_role, profile, question_count)
        except Exception:
            plan = fallback_plan(candidate.target_role, question_count)
        interview.question_plan_json = plan
        interview.status = "in_progress"
        interview.started_at = datetime.utcnow()
        db.add(InterviewTurn(
            id=new_id("turn"),
            interview_id=interview.id,
            turn_number=1,
            speaker="interviewer",
            content=plan[0]["question"],
            question_category=plan[0].get("category"),
        ))
        db.commit()
        st.session_state.interview = {"id": interview.id, "count": question_count, "progress": 0, "plan": plan}
        st.session_state.messages = [{"speaker": "interviewer", "content": plan[0]["question"]}]
        db.close()
        st.session_state.page = "interview"
        st.rerun()

elif page == "interview":
    brand()
    interview_state = st.session_state.interview
    st.markdown(f'<p class="kicker">LIVE PRACTICE · {st.session_state.candidate["target_role"]}</p>', unsafe_allow_html=True)
    progress = interview_state["progress"]
    st.progress(progress / interview_state["count"])
    st.caption(f"Question {min(progress + 1, interview_state['count'])} of {interview_state['count']}")
    for message in st.session_state.messages:
        role = "user" if message["speaker"] == "candidate" else "assistant"
        with st.chat_message(role):
            st.write(message["content"])
    answer = st.chat_input("Type your answer")
    if answer:
        db = SessionLocal()
        interview = db.query(Interview).filter(Interview.id == interview_state["id"]).first()
        turns = db.query(InterviewTurn).filter(
            InterviewTurn.interview_id == interview_state["id"]
        ).order_by(InterviewTurn.turn_number).all()
        next_number = max([turn.turn_number for turn in turns], default=0) + 1
        db.add(InterviewTurn(
            id=new_id("turn"),
            interview_id=interview.id,
            turn_number=next_number,
            speaker="candidate",
            content=answer,
        ))
        db.flush()
        candidate_count = progress + 1
        st.session_state.messages.append({"speaker": "candidate", "content": answer})
        if candidate_count >= interview_state["count"]:
            interview.status = "completed"
            interview.ended_at = datetime.utcnow()
            db.commit()
            db.close()
            st.session_state.interview["progress"] = candidate_count
            st.session_state.page = "evaluate"
            st.rerun()
        else:
            transcript = [
                {"speaker": turn.speaker, "content": turn.content}
                for turn in turns
            ] + [{"speaker": "candidate", "content": answer}]
            try:
                next_question = generate_next_question(
                    st.session_state.candidate["target_role"],
                    interview_state["plan"],
                    transcript,
                    answer,
                )
            except Exception:
                index = min(candidate_count, len(interview_state["plan"]) - 1)
                next_question = interview_state["plan"][index]["question"]
            db.add(InterviewTurn(
                id=new_id("turn"),
                interview_id=interview.id,
                turn_number=next_number + 1,
                speaker="interviewer",
                content=next_question,
                question_category=interview_state["plan"][min(candidate_count, len(interview_state["plan"]) - 1)].get("category"),
            ))
            db.commit()
            db.close()
            st.session_state.messages.append({"speaker": "interviewer", "content": next_question})
            st.session_state.interview["progress"] = candidate_count
            st.rerun()
    if st.button("End interview", key="end_interview"):
        st.session_state.page = "evaluate"
        st.rerun()

elif page == "evaluate":
    brand()
    st.markdown('<p class="kicker">INTERVIEW REPORT</p><h1>Your interview, evaluated.</h1>', unsafe_allow_html=True)
    db = SessionLocal()
    interview_state = st.session_state.interview
    interview = db.query(Interview).filter(Interview.id == interview_state["id"]).first()
    turns = db.query(InterviewTurn).filter(
        InterviewTurn.interview_id == interview_state["id"]
    ).order_by(InterviewTurn.turn_number).all()
    resume = db.query(Resume).filter(Resume.id == interview.resume_id).first()
    candidate_answers = [turn for turn in turns if turn.speaker == "candidate"]
    interview.status = "evaluating"
    interview.ended_at = interview.ended_at or datetime.utcnow()
    db.commit()
    try:
        output = evaluate(
            st.session_state.candidate["target_role"],
            resume.profile_json or {},
            interview.question_plan_json or [],
            [{"speaker": turn.speaker, "content": turn.content} for turn in turns],
        ).model_dump()
    except Exception:
        output = fallback_evaluation(len(candidate_answers))
    try:
        overall = calculate_weighted_score(output["category_scores"])
    except Exception:
        for key in ("role_knowledge", "problem_solving", "communication", "practical_experience", "adaptability"):
            output["category_scores"].setdefault(key, {"score": 2.5, "reason": "Insufficient category evidence."})
        overall = calculate_weighted_score(output["category_scores"])
    report = EvaluationReport(
        id=new_id("report"),
        interview_id=interview.id,
        overall_score=overall,
        category_scores_json=output["category_scores"],
        strengths_json=output["strengths"],
        improvements_json=output["improvements"],
        recommended_topics_json=output["recommended_topics"],
        summary=output["summary"],
        limitations_json=output["limitations"],
    )
    db.add(report)
    interview.status = "evaluated"
    db.commit()
    db.close()
    st.metric("Overall practice score", f"{overall:.1f} / 100")
    st.progress(min(overall / 100, 1.0))
    left, right = st.columns(2)
    labels = {
        "role_knowledge": "Technical knowledge",
        "problem_solving": "Problem-solving",
        "communication": "Communication",
        "practical_experience": "Practical experience",
        "adaptability": "Adaptability",
    }
    with left:
        st.markdown('<div class="card"><h3>Performance breakdown</h3>', unsafe_allow_html=True)
        for key, item in output["category_scores"].items():
            st.write(f"**{labels.get(key, key)} — {item['score']}/5**")
            st.progress(item["score"] / 5)
            st.caption(item["reason"])
        st.markdown("</div>", unsafe_allow_html=True)
    with right:
        st.markdown('<div class="card"><h3>Feedback</h3>', unsafe_allow_html=True)
        st.write(output["summary"])
        st.write("**Strengths**")
        for item in output["strengths"]:
            st.write(f"- {item}")
        st.write("**Areas to improve**")
        for item in output["improvements"]:
            st.write(f"- {item}")
        st.write("**Recommended topics**")
        for item in output["recommended_topics"]:
            st.write(f"- {item}")
        st.markdown("</div>", unsafe_allow_html=True)
    if st.button("Practise again", type="primary", key="practice_again"):
        st.session_state.page = "mode"
        st.session_state.messages = []
        st.session_state.interview = None
        st.rerun()
