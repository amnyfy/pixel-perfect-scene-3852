import os

import httpx

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    UploadFile,
)

from sqlalchemy.orm import Session

from database import get_db
from auth import get_current_user
from interviews import owned_interview
from face_observation_policy import face_observations


router = APIRouter(
    prefix="/api/interviews",
    tags=["Vision"],
)

VISION_SERVICE_URL = os.getenv(
    "VISION_SERVICE_URL",
    "http://127.0.0.1:8002",
).rstrip("/")

MAX_IMAGE_SIZE = 1024 * 1024


@router.post("/{interview_id}/vision/detect")
def detect_candidate(
    interview_id: str,
    file: UploadFile = File(...),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = owned_interview(
        interview_id,
        user,
        db,
    )

    if interview.status != "scheduled":
        raise HTTPException(
            status_code=409,
            detail="Interview is not active."
        )

    if not interview.job_description:
        raise HTTPException(
            status_code=409,
            detail="Interview preparation is required."
        )

    if file.content_type not in {
        "image/jpeg",
        "image/png",
    }:
        raise HTTPException(
            status_code=415,
            detail="Unsupported image format."
        )

    data = file.file.read(MAX_IMAGE_SIZE + 1)

    if not data:
        raise HTTPException(
            status_code=422,
            detail="Empty image."
        )

    if len(data) > MAX_IMAGE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Image exceeds 1 MB."
        )

    observation_user_id = str(user.id)
    face_observations.clear(
        observation_user_id, interview_id
    )

    db.rollback()

    try:
        with httpx.Client(
            timeout=10.0
        ) as client:
            response = client.post(
                f"{VISION_SERVICE_URL}/detect",
                files={
                    "file": (
                        "frame.jpg",
                        data,
                        file.content_type,
                    )
                },
            )

    except httpx.RequestError:
        raise HTTPException(
            status_code=503,
            detail="Vision service unavailable."
        )

    if response.status_code != 200:
        raise HTTPException(
            status_code=502,
            detail="Face detection failed."
        )

    try:
        result = response.json()
    except ValueError:
        raise HTTPException(
            status_code=502,
            detail="Invalid vision response."
        )

    if not isinstance(result, dict):
        raise HTTPException(
            status_code=502,
            detail="Invalid vision response."
        )

    count = result.get("face_count")
    status = result.get("status")

    expected = (
        "no_face" if count == 0
        else "single_face" if count == 1
        else "multiple_faces"
    )

    if (
        type(count) is not int
        or count < 0
        or status != expected
    ):
        raise HTTPException(
            status_code=502,
            detail="Invalid face detection result."
        )

    face_observations.record(
        observation_user_id,
        interview_id,
        status,
    )

    return {
        "face_count": count,
        "status": status,
        "face_present": count > 0,
        "single_face": count == 1,
    }
