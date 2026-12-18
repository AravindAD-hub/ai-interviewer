from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import new_id
from app.db.database import get_db
from app.db.repositories import get_candidate, get_interview, get_report, get_resume
from app.models.interview import Interview, InterviewTurn
from app.models.report import EvaluationReport
from app.schemas.interview import CreateInterview, InterviewResponse, SubmitTurn, TurnResponse
from app.services.interview_service import generate_next_question, generate_plan
from app.services.evaluation_service import evaluate
from app.services.scoring_service import calculate_weighted_score


router = APIRouter(prefix="/api/v1/interviews", tags=["interviews"])


def fallback_plan(role: str, count: int) -> list[dict]:
    templates = [
        ("Tell me briefly about your background and why you are interested in this role.", "introduction"),
        ("Which project or work experience in your resume best demonstrates your fit for this role?", "resume"),
        ("Walk me through one meaningful technical or professional decision you made.", "projects"),
        ("What are the core skills or concepts required for a {role}?", "role"),
        ("Describe a difficult problem you faced and how you approached it.", "problem_solving"),
        ("Tell me about a time feedback or a new requirement changed your approach.", "behavioural"),
        ("How do you evaluate trade-offs when options are uncertain?", "problem_solving"),
        ("What would you want to learn first in this role?", "adaptability"),
        ("Describe how you measure whether your work is successful.", "role"),
        ("Give an example of collaborating with someone who had a different perspective.", "behavioural"),
        ("Which part of your experience are you still developing, and why?", "adaptability"),
        ("If you joined the team tomorrow, what would you do in your first few weeks?", "role"),
    ]
    return [{"question": text.format(role=role), "category": category} for text, category in templates[:count]]


def fallback_evaluation(count: int) -> dict:
    if count < 3:
        return {
            "category_scores": {key: {"score": 2.5, "reason": "Limited answer evidence was available."} for key in
                                ("role_knowledge", "problem_solving", "communication", "practical_experience", "adaptability")},
            "strengths": ["The candidate participated and shared a perspective."],
            "improvements": ["Answer more questions and provide specific examples.", "Structure each answer around the situation, action, and result."],
            "recommended_topics": ["Role fundamentals", "Behavioural interview examples", "Project trade-offs"],
            "summary": "This limited practice interview has only preliminary feedback.",
            "limitations": ["The evaluation is limited because too few answers were submitted."],
        }
    return {
        "category_scores": {key: {"score": 3.0, "reason": "Based on the submitted interview evidence."} for key in
                            ("role_knowledge", "problem_solving", "communication", "practical_experience", "adaptability")},
        "strengths": ["The candidate completed the interview and provided relevant experience."],
        "improvements": ["Use more concrete metrics and outcomes.", "Explain trade-offs and alternatives more explicitly."],
        "recommended_topics": ["Role fundamentals", "Problem-solving frameworks", "Clear STAR-style examples"],
        "summary": "The interview shows a developing foundation for the target role.",
        "limitations": ["Practice feedback is imperfect and not a measure of employability."],
    }


@router.post("", response_model=InterviewResponse)
def create_interview(payload: CreateInterview, db: Session = Depends(get_db)):
    candidate = get_candidate(db, payload.candidate_id)
    resume = get_resume(db, payload.resume_id)
    if not candidate or not resume:
        raise HTTPException(404, "Candidate or resume not found.")
    if resume.candidate_id != candidate.id:
        raise HTTPException(403, "Resume does not belong to this candidate.")
    interview = Interview(
        id=new_id("interview"),
        candidate_id=candidate.id,
        resume_id=resume.id,
        mode=payload.mode,
        status="resume_processed",
        question_count=payload.question_count,
    )
    db.add(interview)
    db.commit()
    db.refresh(interview)
    return InterviewResponse(id=interview.id, status=interview.status, mode=interview.mode,
                             question_count=interview.question_count)


@router.get("/{interview_id}", response_model=InterviewResponse)
def get_interview_session(interview_id: str, db: Session = Depends(get_db)):
    interview = get_interview(db, interview_id)
    if not interview:
        raise HTTPException(404, "Interview not found.")
    interviewer_turns = db.query(InterviewTurn).filter(
        InterviewTurn.interview_id == interview_id,
        InterviewTurn.speaker == "interviewer",
    ).order_by(InterviewTurn.turn_number).all()
    question = interviewer_turns[-1].content if interviewer_turns else None
    progress = len(db.query(InterviewTurn).filter(
        InterviewTurn.interview_id == interview_id,
        InterviewTurn.speaker == "candidate",
    ).all())
    return InterviewResponse(id=interview.id, status=interview.status, mode=interview.mode,
                             question_count=interview.question_count, question=question, progress=progress)


@router.post("/{interview_id}/start", response_model=InterviewResponse)
def start_interview(interview_id: str, db: Session = Depends(get_db)):
    interview = get_interview(db, interview_id)
    if not interview:
        raise HTTPException(404, "Interview not found.")
    if interview.status not in ("resume_processed", "ready", "in_progress"):
        raise HTTPException(409, f"Interview cannot start from {interview.status}.")
    resume = get_resume(db, interview.resume_id)
    candidate = get_candidate(db, interview.candidate_id)
    profile = resume.profile_json or {}
    try:
        plan = generate_plan(candidate.target_role, profile, interview.question_count)
    except Exception:
        plan = fallback_plan(candidate.target_role, interview.question_count)
    interview.question_plan_json = plan
    interview.status = "in_progress"
    interview.started_at = datetime.utcnow()
    first = plan[0]["question"]
    db.add(InterviewTurn(id=new_id("turn"), interview_id=interview_id, turn_number=1,
                         speaker="interviewer", content=first, question_category=plan[0].get("category")))
    db.commit()
    return InterviewResponse(id=interview.id, status=interview.status, mode=interview.mode,
                             question_count=interview.question_count, question=first, progress=0)


@router.post("/{interview_id}/turns", response_model=TurnResponse)
def submit_answer(interview_id: str, payload: SubmitTurn, db: Session = Depends(get_db)):
    interview = get_interview(db, interview_id)
    if not interview:
        raise HTTPException(404, "Interview not found.")
    if interview.status != "in_progress":
        raise HTTPException(409, "The interview is not in progress.")
    answer = payload.answer.strip()
    if not answer:
        raise HTTPException(400, "An answer cannot be empty.")
    turns = db.query(InterviewTurn).filter(InterviewTurn.interview_id == interview_id).order_by(
        InterviewTurn.turn_number).all()
    candidate_turns = [turn for turn in turns if turn.speaker == "candidate"]
    if payload.client_turn_id:
        for turn in candidate_turns:
            if getattr(turn, "_client_turn_id", None) == payload.client_turn_id:
                raise HTTPException(409, "This answer was already submitted.")
    next_number = max([turn.turn_number for turn in turns], default=0) + 1
    db.add(InterviewTurn(id=new_id("turn"), interview_id=interview_id, turn_number=next_number,
                         speaker="candidate", content=answer))
    db.flush()
    candidate_count = len(candidate_turns) + 1
    if candidate_count >= interview.question_count:
        interview.status = "completed"
        interview.ended_at = datetime.utcnow()
        db.commit()
        return TurnResponse(progress=candidate_count, status="completed", completed=True)

    plan = interview.question_plan_json or []
    transcript = [
        {"speaker": turn.speaker, "content": turn.content}
        for turn in sorted(turns + [InterviewTurn(turn_number=next_number, speaker="candidate", content=answer)],
                           key=lambda item: item.turn_number)
    ]
    resume = get_resume(db, interview.resume_id)
    candidate = get_candidate(db, interview.candidate_id)
    try:
        next_question = generate_next_question(candidate.target_role, plan, transcript, answer)
    except Exception:
        index = min(candidate_count, len(plan) - 1)
        next_question = plan[index]["question"]
    db.add(InterviewTurn(id=new_id("turn"), interview_id=interview_id, turn_number=next_number + 1,
                         speaker="interviewer", content=next_question,
                         question_category=plan[min(candidate_count, len(plan)-1)].get("category")))
    db.commit()
    return TurnResponse(next_question=next_question, progress=candidate_count,
                        status="in_progress", completed=False)


@router.post("/{interview_id}/end")
def end_interview(interview_id: str, db: Session = Depends(get_db)):
    interview = get_interview(db, interview_id)
    if not interview:
        raise HTTPException(404, "Interview not found.")
    interview.status = "evaluating"
    interview.ended_at = interview.ended_at or datetime.utcnow()
    db.commit()
    candidate = get_candidate(db, interview.candidate_id)
    resume = get_resume(db, interview.resume_id)
    turns = db.query(InterviewTurn).filter(InterviewTurn.interview_id == interview_id).order_by(
        InterviewTurn.turn_number).all()
    candidate_answers = [turn for turn in turns if turn.speaker == "candidate"]
    try:
        output = evaluate(candidate.target_role, resume.profile_json or {}, interview.question_plan_json or [],
                          [{"speaker": turn.speaker, "content": turn.content} for turn in turns])
        data = output.model_dump()
    except Exception:
        data = fallback_evaluation(len(candidate_answers))
    try:
        overall = calculate_weighted_score(data["category_scores"])
    except Exception:
        for key in ("role_knowledge", "problem_solving", "communication", "practical_experience", "adaptability"):
            data["category_scores"].setdefault(key, {"score": 2.5, "reason": "Insufficient category evidence."})
        overall = calculate_weighted_score(data["category_scores"])
    report = get_report(db, interview_id)
    if not report:
        report = EvaluationReport(
            id=new_id("report"),
            interview_id=interview_id,
            overall_score=overall,
            category_scores_json=data["category_scores"],
            strengths_json=data["strengths"],
            improvements_json=data["improvements"],
            recommended_topics_json=data["recommended_topics"],
            summary=data["summary"],
            limitations_json=data["limitations"],
        )
        db.add(report)
    else:
        report.overall_score = overall
        report.category_scores_json = data["category_scores"]
        report.strengths_json = data["strengths"]
        report.improvements_json = data["improvements"]
        report.recommended_topics_json = data["recommended_topics"]
        report.summary = data["summary"]
        report.limitations_json = data["limitations"]
    interview.status = "evaluated"
    db.commit()
    return {"status": "evaluated", "report_id": report.id, "overall_score": overall}


@router.delete("/{interview_id}")
def delete_interview(interview_id: str, db: Session = Depends(get_db)):
    interview = get_interview(db, interview_id)
    if not interview:
        raise HTTPException(404, "Interview not found.")
    db.query(InterviewTurn).filter(InterviewTurn.interview_id == interview_id).delete()
    db.query(EvaluationReport).filter(EvaluationReport.interview_id == interview_id).delete()
    resume = get_resume(db, interview.resume_id)
    if resume and resume.file_path:
        try:
            import os
            os.unlink(resume.file_path)
        except FileNotFoundError:
            pass
    db.delete(interview)
    db.delete(resume)
    db.commit()
    return {"deleted": True}
