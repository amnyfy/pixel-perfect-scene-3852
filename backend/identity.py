from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from auth import get_current_user
from database import get_db


router = APIRouter(
    prefix="/api/identity",
    tags=["Candidate Identity"],
)


class EnrollmentRequest(BaseModel):
    declared_name: str = Field(
        min_length=2,
        max_length=150,
    )

    consent: bool


@router.get("/status")
def identity_status(
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    record = db.execute(
        text("""
            SELECT declared_name, status,
                   requested_at, reviewed_at
            FROM candidate_verifications
            WHERE user_id = :uid
        """),
        {"uid": str(user.id)},
    ).mappings().first()

    if record is None:
        return {"status": "not_enrolled"}

    return dict(record)


@router.post("/enroll")
def enroll(
    request: EnrollmentRequest,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not request.consent:
        raise HTTPException(
            status_code=422,
            detail="Verification consent is required.",
        )

    name = request.declared_name.strip()

    if len(name) < 2:
        raise HTTPException(
            status_code=422,
            detail="Enter a valid name.",
        )

    result = db.execute(
        text("""
            INSERT INTO candidate_verifications (
                user_id, declared_name
            )
            VALUES (:uid, :name)
            ON CONFLICT (user_id)
            DO UPDATE SET
                declared_name = EXCLUDED.declared_name,
                status = 'pending',
                consent_at = NOW(),
                requested_at = NOW(),
                reviewed_at = NULL,
                reviewer = NULL,
                review_note = NULL
            WHERE candidate_verifications.status
                = 'rejected'
            RETURNING status
        """),
        {
            "uid": str(user.id),
            "name": name,
        },
    ).scalar_one_or_none()

    if result is None:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Verification already requested or approved.",
        )

    db.commit()

    return {"status": "pending"}
