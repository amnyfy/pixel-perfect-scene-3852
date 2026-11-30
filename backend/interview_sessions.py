from interview_security import require_secure_environment
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import get_db
from models import User
from auth import get_current_user
from interviews import owned_interview

from interview_models import (
    InterviewMessage,
    AssessmentReport
)

from session_schemas import (
    PrepareRequest,
    AnswerRequest,
    SessionResponse,
    SavedMessage,
    SavedReport
)

router = APIRouter(
    prefix="/api/interviews",
    tags=["Interview Sessions"]
)

TOTAL_QUESTIONS = 5


def get_messages(db, interview_id):
    return list(db.scalars(
        select(InterviewMessage)
        .where(
            InterviewMessage.interview_id == interview_id
        )
        .order_by(InterviewMessage.sequence_number)
    ).all())


def add_message(db, interview_id, speaker, text):
    messages = get_messages(db, interview_id)

    sequence = (
        messages[-1].sequence_number + 1
        if messages else 1
    )

    message = InterviewMessage(
        interview_id=interview_id,
        speaker=speaker,
        text=text,
        sequence_number=sequence
    )

    db.add(message)
    db.flush()

    return message


def build_history(messages):
    from main import Turn

    history = []

    for index in range(0, len(messages) - 1, 2):
        question = messages[index]
        answer = messages[index + 1]

        if (
            question.speaker == "interviewer"
            and answer.speaker == "candidate"
        ):
            history.append(Turn(
                question=question.text,
                answer=answer.text
            ))

    return history


def serialize_session(db, interview):
    messages = get_messages(db, interview.id)

    report = db.get(
        AssessmentReport, interview.id
    )

    return SessionResponse(
        interviewId=interview.id,
        status=interview.status,
        jd=interview.job_description,
        analysis=interview.jd_analysis,
        startedAt=interview.started_at,
        questionsAnswered=interview.questions_answered,
        totalQuestions=TOTAL_QUESTIONS,
        messages=[
            SavedMessage(
                id=m.id,
                speaker=m.speaker,
                text=m.text,
                sequenceNumber=m.sequence_number,
                createdAt=m.created_at
            )
            for m in messages
        ],
        report=SavedReport(
            score=report.score,
            strengths=report.strengths,
            improvements=report.improvements,
            not_assessed=report.not_assessed,
            assessment_details=report.assessment_details
        ) if report else None
    )


def require_scheduled(interview):
    if interview.status != "scheduled":
        raise HTTPException(
            409, "Interview is no longer active."
        )


@router.put(
    "/{interview_id}/prepare",
    response_model=SessionResponse
)
async def prepare_interview(
    interview_id: str,
    data: PrepareRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    from main import get_interview_plan

    interview = owned_interview(
        interview_id, user, db
    )

    require_scheduled(interview)

    if interview.started_at:
        raise HTTPException(
            409, "Interview has already started."
        )

    jd = data.jd.strip()

    if len(jd) < 20:
        raise HTTPException(
            422, "Job description is too short."
        )

    analysis = await get_interview_plan(jd)

    db.refresh(interview, with_for_update=True)
    require_scheduled(interview)

    if interview.started_at:
        raise HTTPException(
            409, "Interview has already started."
        )

    interview.job_description = jd
    interview.jd_analysis = analysis.model_dump()

    db.commit()

    return serialize_session(db, interview)


@router.get(
    "/{interview_id}/session",
    response_model=SessionResponse
)
def get_session(
    interview_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    interview = owned_interview(
        interview_id, user, db
    )

    return serialize_session(db, interview)


@router.post(
    "/{interview_id}/start",
    response_model=SessionResponse, dependencies=[Depends(require_secure_environment)])
async def start_interview(
    interview_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    from main import Session as AISession
    from main import question

    interview = owned_interview(
        interview_id, user, db
    )

    require_scheduled(interview)

    if interview.started_at:
        return serialize_session(db, interview)

    if not interview.job_description:
        raise HTTPException(
            422, "Prepare the job description first."
        )

    jd = interview.job_description

    from main import restore_saved_interview_plan
    restore_saved_interview_plan(
        interview.job_description,
        interview.jd_analysis,
    )

    result = await question(
        AISession(
            jd=jd,
            history=[],
            difficulty=interview.difficulty, interview_type=interview.type)
    )

    db.refresh(interview, with_for_update=True)
    require_scheduled(interview)

    if interview.started_at:
        return serialize_session(db, interview)

    if interview.job_description != jd:
        raise HTTPException(
            409, "Job description changed. Retry."
        )

    interview.started_at = datetime.now(timezone.utc)

    add_message(
        db, interview.id,
        "interviewer", result.question
    )

    db.commit()

    return serialize_session(db, interview)


@router.post(
    "/{interview_id}/answer",
    response_model=SessionResponse, dependencies=[Depends(require_secure_environment)])
async def submit_answer(
    interview_id: str,
    data: AnswerRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    from main import Session as AISession
    from main import question, Turn

    interview = owned_interview(
        interview_id, user, db
    )

    require_scheduled(interview)

    if not interview.started_at:
        raise HTTPException(
            409, "Start the interview first."
        )

    messages = get_messages(db, interview.id)

    if not messages:
        raise HTTPException(
            409, "No active question."
        )

    latest = messages[-1]

    if (
        latest.speaker != "interviewer"
        or latest.id != data.question_id
    ):
        raise HTTPException(
            409, "Question already answered or invalid."
        )

    answer = data.answer.strip()

    if not answer:
        raise HTTPException(
            422, "Answer cannot be empty."
        )

    history = build_history(messages)

    history.append(Turn(
        question=latest.text,
        answer=answer
    ))

    if len(history) > TOTAL_QUESTIONS:
        raise HTTPException(
            409, "All questions already answered."
        )

    next_question = None

    if len(history) < TOTAL_QUESTIONS:
        from main import restore_saved_interview_plan
        restore_saved_interview_plan(
            interview.job_description,
            interview.jd_analysis,
        )

        result = await question(
            AISession(
                jd=interview.job_description,
                history=history,
                difficulty=interview.difficulty, interview_type=interview.type)
        )
        next_question = result.question

    db.refresh(interview, with_for_update=True)
    require_scheduled(interview)

    current = get_messages(db, interview.id)

    if (
        not current
        or current[-1].id != data.question_id
        or current[-1].speaker != "interviewer"
    ):
        raise HTTPException(
            409, "Question already answered."
        )

    add_message(
        db, interview.id,
        "candidate", answer
    )

    interview.questions_answered = len(history)

    if next_question:
        add_message(
            db, interview.id,
            "interviewer", next_question
        )

    db.commit()

    return serialize_session(db, interview)


@router.post(
    "/{interview_id}/complete",
    response_model=SessionResponse, dependencies=[Depends(require_secure_environment)])
async def complete_interview(
    interview_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    from main import Session as AISession
    from main import report

    interview = owned_interview(
        interview_id, user, db
    )

    if interview.status == "completed":
        return serialize_session(db, interview)

    require_scheduled(interview)

    messages = get_messages(db, interview.id)
    history = build_history(messages)

    if len(history) != TOTAL_QUESTIONS:
        raise HTTPException(
            422, "Answer all five questions first."
        )

    from main import restore_saved_interview_plan
    restore_saved_interview_plan(
        interview.job_description,
        interview.jd_analysis,
    )

    result = await report(
        AISession(
            jd=interview.job_description,
            history=history,
            difficulty=interview.difficulty,
            interview_type=interview.type
        )
    )

    db.refresh(interview, with_for_update=True)

    if interview.status == "completed":
        return serialize_session(db, interview)

    require_scheduled(interview)

    saved_report = AssessmentReport(
        interview_id=interview.id,
        score=result.score,
        strengths=result.strengths,
        improvements=result.improvements,
        not_assessed=result.not_assessed,
        assessment_details=result.assessment_details
    )

    db.add(saved_report)

    interview.score = result.score
    interview.status = "completed"
    interview.questions_answered = len(history)

    db.commit()

    return serialize_session(db, interview)


@router.get(
    "/{interview_id}/report",
    response_model=SavedReport
)
def get_report(
    interview_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    interview = owned_interview(
        interview_id, user, db
    )

    report = db.get(
        AssessmentReport, interview.id
    )

    if report is None:
        raise HTTPException(
            404, "Assessment report not available."
        )

    return SavedReport(
        score=report.score,
        strengths=report.strengths,
        improvements=report.improvements,
        not_assessed=report.not_assessed,
            assessment_details=report.assessment_details
    )
