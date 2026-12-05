from passive_session_policy import passive_sessions
from datetime import datetime, timezone
from interview_schemas import InterviewReschedule
from fastapi import (
    APIRouter, Depends, HTTPException
)

from sqlalchemy import select
from sqlalchemy.orm import Session

from database import get_db
from models import User
from auth import get_current_user
from interview_models import Interview
from interview_schemas import (
    InterviewCreate,
    InterviewResponse
)


router = APIRouter(
    prefix="/api/interviews",
    tags=["Interviews"]
)


def serialize(interview):
    return InterviewResponse(
        id=interview.id,
        role=interview.role,
        type=interview.type,
        difficulty=interview.difficulty,
        duration=interview.duration,
        scheduledAt=interview.scheduled_at,
        startedAt=interview.started_at,
        status=interview.status,
        topics=interview.topics,
        resumeName=interview.resume_name,
        score=interview.score,
        questionsAnswered=interview.questions_answered
    )


def owned_interview(
    interview_id: str,
    user: User,
    db: Session,
    lock: bool = False
):
    query = select(Interview).where(
        Interview.id == interview_id,
        Interview.user_id == user.id
    )

    if lock:
        query = query.with_for_update()

    interview = db.scalar(query)

    if interview is None:
        raise HTTPException(
            404, "Interview not found."
        )

    return interview


@router.post(
    "",
    response_model=InterviewResponse,
    status_code=201
)
def create_interview(
    data: InterviewCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    interview = Interview(
        user_id=user.id,
        role=data.role,
        type=data.type,
        difficulty=data.difficulty,
        duration=data.duration,
        scheduled_at=data.scheduledAt,
        topics=data.topics,
        resume_name=data.resumeName,
        status="scheduled"
    )

    db.add(interview)
    db.commit()
    db.refresh(interview)

    return serialize(interview)


@router.get(
    "",
    response_model=list[InterviewResponse]
)
def list_interviews(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    interviews = db.scalars(
        select(Interview)
        .where(Interview.user_id == user.id)
        .order_by(Interview.scheduled_at.desc())
    ).all()

    return [
        serialize(item) for item in interviews
    ]


@router.get(
    "/{interview_id}",
    response_model=InterviewResponse
)
def get_interview(
    interview_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    interview = owned_interview(
        interview_id, user, db
    )

    return serialize(interview)


@router.patch(
    "/{interview_id}/cancel",
    response_model=InterviewResponse
)
def cancel_interview(
    interview_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    interview = owned_interview(
        interview_id, user, db, lock=True
    )

    if interview.status != "scheduled" or interview.started_at is not None:
        raise HTTPException(
            409,
            "Only scheduled interviews that have not started can be cancelled."
        )

    interview.status = "cancelled"

    db.commit()

    from passkey_api import invalidate_grants

    invalidate_grants(user.id, interview_id)

    passive_sessions.clear(
        user.id, interview_id
    )
    db.refresh(interview)

    return serialize(interview)


@router.patch(
    "/{interview_id}/reschedule",
    response_model=InterviewResponse
)
def reschedule_interview(
    interview_id: str,
    data: InterviewReschedule,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    interview = owned_interview(
        interview_id, user, db, lock=True
    )

    if (
        interview.status != "scheduled"
        or interview.started_at is not None
    ):
        raise HTTPException(
            409,
            "Only scheduled interviews that have not started can be rescheduled."
        )

    if data.scheduledAt <= datetime.now(timezone.utc):
        raise HTTPException(
            422,
            "Choose a future date and time."
        )

    interview.scheduled_at = data.scheduledAt

    db.commit()

    from passkey_api import invalidate_grants

    invalidate_grants(user.id, interview_id)

    passive_sessions.clear(
        user.id, interview_id
    )
    db.refresh(interview)

    return serialize(interview)
