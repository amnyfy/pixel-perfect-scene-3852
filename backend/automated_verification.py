import os
import secrets
import time
from threading import Lock

import httpx

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
)

from sqlalchemy.orm import Session

from auth import get_current_user
from database import get_db
from interviews import owned_interview


router = APIRouter(
    prefix="/api/interviews",
    tags=["Automated Verification"],
)

VISION_URL = os.getenv(
    "VISION_SERVICE_URL",
    "http://127.0.0.1:8002",
).rstrip("/")

CHALLENGE_TTL = 90
VERIFICATION_TTL = 120

challenges = {}
lock = Lock()


def validate_interview(interview_id, user, db):
    interview = owned_interview(
        interview_id,
        user,
        db,
    )

    if (
        interview.status != "scheduled"
        or not interview.job_description
    ):
        raise HTTPException(
            status_code=409,
            detail="Prepared interview required.",
        )


def public_state(state):
    passed = state["index"] >= len(state["sequence"])

    return {
        "challenge_id": state["id"],
        "passed": passed,
        "step": state["index"],
        "total_steps": len(state["sequence"]),
        "instruction": (
            None if passed
            else state["sequence"][state["index"]]
        ),
    }


@router.post("/{interview_id}/verification/challenge")
def create_challenge(
    interview_id: str,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    validate_interview(interview_id, user, db)

    turns = ["image_left", "image_right"]

    secrets.SystemRandom().shuffle(turns)

    key = (str(user.id), interview_id)

    now = time.monotonic()

    state = {
        "id": secrets.token_urlsafe(24),
        "sequence": [
            "forward",
            turns[0],
            "forward",
            turns[1],
            "forward",
        ],
        "index": 0,
        "matches": 0,
        "expires": now + CHALLENGE_TTL,
        "last_sample": 0.0,
        "busy": False,
    }

    with lock:
        for old_key in list(challenges):
            if challenges[old_key]["expires"] <= now:
                del challenges[old_key]

        if key not in challenges and len(challenges) >= 1000:
            raise HTTPException(
                status_code=503,
                detail="Verification capacity reached.",
            )

        challenges[key] = state

        return public_state(state)


@router.post("/{interview_id}/verification/sample")
def submit_sample(
    interview_id: str,
    challenge_id: str = Form(...),
    file: UploadFile = File(...),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    validate_interview(interview_id, user, db)

    key = (str(user.id), interview_id)

    if file.content_type != "image/jpeg":
        raise HTTPException(
            status_code=415,
            detail="JPEG frame required.",
        )

    data = file.file.read(1024 * 1024 + 1)

    if not data or len(data) > 1024 * 1024:
        raise HTTPException(
            status_code=422,
            detail="Invalid frame size.",
        )

    with lock:
        state = challenges.get(key)
        now = time.monotonic()

        if (
            not state
            or state["id"] != challenge_id
            or state["expires"] <= now
        ):
            raise HTTPException(
                status_code=409,
                detail="Challenge expired. Restart verification.",
            )

        if state["index"] >= len(state["sequence"]):
            return public_state(state)

        if state["busy"] or now - state["last_sample"] < 0.7:
            raise HTTPException(
                status_code=429,
                detail="Please wait before the next frame.",
            )

        state["busy"] = True
        state["last_sample"] = now

    db.rollback()

    try:
        try:
            with httpx.Client(timeout=10.0) as client:
                response = client.post(
                    f"{VISION_URL}/movement",
                    files={
                        "file": (
                            "frame.jpg",
                            data,
                            "image/jpeg",
                        )
                    },
                )

            response.raise_for_status()
            result = response.json()

        except (httpx.HTTPError, ValueError):
            raise HTTPException(
                status_code=503,
                detail="Movement service unavailable.",
            )

        if not isinstance(result, dict):
            raise HTTPException(
                status_code=502,
                detail="Invalid movement response.",
            )

        with lock:
            if (
                challenges.get(key) is not state
                or state["expires"] <= time.monotonic()
            ):
                raise HTTPException(
                    status_code=409,
                    detail="Challenge expired or replaced.",
                )

            expected = state["sequence"][state["index"]]

            if (
                result.get("face_count") == 1
                and result.get("movement") == expected
            ):
                state["matches"] += 1
            else:
                state["matches"] = 0

            if state["matches"] >= 2:
                state["index"] += 1
                state["matches"] = 0

            if state["index"] == len(state["sequence"]):
                state["expires"] = (
                    time.monotonic() + VERIFICATION_TTL
                )

            return public_state(state)

    finally:
        with lock:
            state["busy"] = False


def verification_passed(user_id, interview_id):
    key = (str(user_id), str(interview_id))

    with lock:
        state = challenges.get(key)

        return bool(
            state
            and state["expires"] > time.monotonic()
            and state["index"] == len(state["sequence"])
        )
