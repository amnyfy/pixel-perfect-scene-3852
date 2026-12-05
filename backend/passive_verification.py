"""Experimental authenticated camera observations.

Does not authorize interviews or verify identity.
"""

import os

from passive_session_policy import passive_sessions
from passive_request_policy import passive_requests


import httpx

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    UploadFile,
)

from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.orm import Session

from auth import get_current_user
from database import get_db
from interviews import owned_interview

from enrollment_policy import POLICY_VERSION
from passive_response_policy import PassiveObservation


router = APIRouter(
    prefix="/api/interviews",
    tags=["Passive Camera Observations"],
)

VISION_URL = os.getenv(
    "VISION_SERVICE_URL",
    "http://127.0.0.1:8002",
).rstrip("/")

MAX_IMAGE_SIZE = 1024 * 1024


def require_consent(db, user_id, lock=False):

    record = db.execute(
        text("""
            SELECT policy_version, consent_at
            FROM candidate_enrollments
            WHERE user_id = :uid
              AND withdrawn_at IS NULL
        """ + (" FOR SHARE" if lock else "")),
        {"uid": str(user_id)},
    ).mappings().first()

    if (
        not record
        or record["policy_version"] != POLICY_VERSION
    ):
        raise HTTPException(
            status_code=403,
            detail="Active enrollment consent required.",
        )

    return record["consent_at"]


def require_active_interview(
    interview_id, user, db, lock=False
):
    interview = owned_interview(
        interview_id, user, db, lock=lock
    )

    if (
        interview.status != "scheduled"
        or not interview.job_description
    ):
        raise HTTPException(
            status_code=409,
            detail="Prepared active interview required.",
        )


@router.post(
    "/{interview_id}/verification/passive/observe",
    response_model=PassiveObservation,
)
def observe_passive_camera(
    interview_id: str,
    file: UploadFile = File(...),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):

    require_active_interview(
        interview_id, user, db
    )

    uid = str(user.id)

    consent_at = require_consent(db, uid)

    signatures = {
        "image/jpeg": bytes.fromhex("ffd8ff"),
        "image/png": bytes.fromhex(
            "89504e470d0a1a0a"
        ),
    }

    content_type = file.content_type

    if content_type not in signatures:
        raise HTTPException(
            status_code=415,
            detail="Unsupported image format.",
        )

    data = file.file.read(MAX_IMAGE_SIZE + 1)

    if not data:
        raise HTTPException(
            status_code=422,
            detail="Empty image.",
        )

    if len(data) > MAX_IMAGE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Image exceeds 1 MB.",
        )

    if not data.startswith(signatures[content_type]):
        raise HTTPException(
            status_code=422,
            detail="Invalid image signature.",
        )

    key = (
        uid,
        str(interview_id),
        consent_at,
    )

    with passive_requests.acquire(key) as accepted:

        if not accepted:
            raise HTTPException(
                status_code=409,
                detail="Camera observation already processing.",
            )

        if not passive_requests.distinct(key, data):
            passive_sessions.clear(uid, interview_id)

            raise HTTPException(
                status_code=409,
                detail="Repeated camera frame.",
            )

        try:
            db.rollback()

            try:
                with httpx.Client(timeout=10.0) as client:

                    response = client.post(
                        f"{VISION_URL}/passive/observe",
                        files={
                            "file": (
                                "frame",
                                data,
                                content_type,
                            )
                        },
                    )

            except httpx.RequestError as error:
                raise HTTPException(
                    status_code=503,
                    detail="Vision service unavailable.",
                ) from error

            if response.status_code == 422:
                raise HTTPException(
                    status_code=422,
                    detail="Invalid camera image.",
                )

            if response.status_code != 200:
                raise HTTPException(
                    status_code=502,
                    detail="Camera observation failed.",
                )

            try:
                observation = PassiveObservation.model_validate(
                    response.json()
                )

            except (ValueError, ValidationError) as error:
                raise HTTPException(
                    status_code=502,
                    detail="Invalid vision response.",
                ) from error

            # Recheck ownership, interview state and consent
            # after the external inference request.

            require_active_interview(
                interview_id, user, db, lock=True
            )

            current_consent = require_consent(db, uid, lock=True)

            if current_consent != consent_at:
                raise HTTPException(
                    status_code=409,
                    detail="Enrollment consent changed. Retry.",
                )

            passive_sessions.record(
                uid,
                interview_id,
                observation.camera_ready,
            )

            return observation
        except Exception:
            passive_sessions.clear(uid, interview_id)
            raise


@router.get(
    "/{interview_id}/verification/passive/status"
)
def passive_status(
    interview_id: str,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    uid = str(user.id)

    try:
        require_active_interview(
            interview_id, user, db
        )

        require_consent(db, uid)

    except HTTPException:
        passive_sessions.clear(uid, interview_id)
        raise

    return {
        "camera_ready": passive_sessions.ready(
            uid, interview_id
        ),
        "identity_verified": False,
        "liveness_verified": False,
    }
