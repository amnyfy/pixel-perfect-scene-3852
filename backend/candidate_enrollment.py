from passive_session_policy import passive_sessions
"""Authenticated candidate enrollment consent API."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from auth import get_current_user
from database import get_db

from enrollment_policy import (
    POLICY_VERSION,
    EnrollmentConsent,
    validate_consent,
    enrollment_status,
)


router = APIRouter(
    prefix="/api/candidate-enrollment",
    tags=["Candidate Enrollment"],
)


@router.get("/status")
def get_status(
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    record = db.execute(
        text("""
            SELECT policy_version,
                   consent_at,
                   withdrawn_at
            FROM candidate_enrollments
            WHERE user_id = :uid
        """),
        {"uid": str(user.id)},
    ).mappings().first()

    return {
        "status": enrollment_status(record),
        "policy_version": POLICY_VERSION,
        "identity_verified": False,
        "biometric_enrolled": False,
        "consent_at": (
            record["consent_at"]
            if record else None
        ),
    }


@router.post("/consent")
def record_consent(
    request: EnrollmentConsent,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        validate_consent(request)
    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error),
        ) from error

    db.execute(
        text("""
            INSERT INTO candidate_enrollments (
                user_id,
                policy_version
            )
            VALUES (:uid, :version)

            ON CONFLICT (user_id)
            DO UPDATE SET
                policy_version = EXCLUDED.policy_version,
                consent_at = NOW(),
                withdrawn_at = NULL,
                updated_at = NOW()

            WHERE candidate_enrollments.withdrawn_at
                IS NOT NULL
                OR candidate_enrollments.policy_version
                    <> EXCLUDED.policy_version
        """),
        {
            "uid": str(user.id),
            "version": POLICY_VERSION,
        },
    )

    db.commit()

    return {
        "status": "consent_recorded",
        "policy_version": POLICY_VERSION,
        "identity_verified": False,
        "biometric_enrolled": False,
    }


@router.delete("/consent")
def withdraw_consent(
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.execute(
        text("""
            UPDATE candidate_enrollments
            SET withdrawn_at = NOW(),
                updated_at = NOW()
            WHERE user_id = :uid
              AND withdrawn_at IS NULL
        """),
        {"uid": str(user.id)},
    )

    db.commit()

    from passkey_api import invalidate_grants

    invalidate_grants(user.id)

    passive_sessions.clear_user(user.id)

    return {
        "status": "withdrawn",
        "identity_verified": False,
        "biometric_enrolled": False,
    }
