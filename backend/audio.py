import os
import logging
from pathlib import Path

import httpx

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    UploadFile,
    HTTPException
)
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy.orm import Session

from database import get_db
from models import User
from auth import get_current_user
from interviews import owned_interview
from interview_sessions import (
    get_messages,
    require_scheduled,
    TOTAL_QUESTIONS
)

logger = logging.getLogger("interview-audio")

router = APIRouter(
    prefix="/api/interviews",
    tags=["Interview Audio"]
)

AUDIO_SERVICE_URL = os.getenv(
    "AUDIO_SERVICE_URL",
    "http://127.0.0.1:8001"
).rstrip("/")

MAX_AUDIO_SIZE = 10 * 1024 * 1024

ALLOWED_EXTENSIONS = {
    ".wav", ".webm", ".ogg", ".mp3",
    ".m4a", ".mp4", ".aac"
}


class TranscriptionResponse(BaseModel):
    transcript: str = Field(min_length=1)
    language: str
    duration: float = Field(ge=0, le=120)
    processing_time: float = Field(ge=0)


@router.post(
    "/{interview_id}/transcribe",
    response_model=TranscriptionResponse
)
def transcribe_answer(
    interview_id: str,
    question_id: str = Form(...),
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    interview = owned_interview(
        interview_id, user, db
    )

    require_scheduled(interview)

    if not interview.started_at:
        raise HTTPException(
            409, "Start the interview first."
        )

    if interview.questions_answered >= TOTAL_QUESTIONS:
        raise HTTPException(
            409, "All questions already answered."
        )

    messages = get_messages(db, interview.id)

    if (
        not messages
        or messages[-1].speaker != "interviewer"
        or str(messages[-1].id) != question_id
    ):
        raise HTTPException(
            409, "Question already answered or invalid."
        )

    suffix = Path(file.filename or "").suffix.lower()

    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            415, "Unsupported audio format."
        )

    data = file.file.read(MAX_AUDIO_SIZE + 1)

    if not data:
        raise HTTPException(
            400, "Audio file is empty."
        )

    if len(data) > MAX_AUDIO_SIZE:
        raise HTTPException(
            413, "Audio file exceeds 10 MB."
        )

    # Release the database transaction before inference.
    db.rollback()

    try:
        with httpx.Client(
            timeout=httpx.Timeout(
                180.0, connect=5.0
            )
        ) as client:
            response = client.post(
                f"{AUDIO_SERVICE_URL}/transcribe",
                files={
                    "file": (
                        f"recording{suffix}",
                        data,
                        file.content_type
                        or "application/octet-stream"
                    )
                }
            )

    except httpx.TimeoutException:
        raise HTTPException(
            504,
            "Speech recognition timed out. Please retry."
        )

    except httpx.RequestError:
        raise HTTPException(
            503,
            "Audio service unavailable. You can type your answer."
        )

    if response.status_code == 503:
        raise HTTPException(
            503,
            "Audio service is busy or unavailable. Please retry.",
            headers={"Retry-After": "3"},
        )

    if response.status_code in (400, 413, 415, 422):
        try:
            detail = response.json().get("detail")
        except ValueError:
            detail = None

        raise HTTPException(
            response.status_code,
            detail if isinstance(detail, str)
            else "Unable to process audio recording."
        )

    if response.status_code != 200:
        logger.warning(
            "Audio service returned status %s",
            response.status_code
        )

        raise HTTPException(
            502, "Speech recognition failed."
        )

    try:
        result = TranscriptionResponse.model_validate(
            response.json()
        )
    except (ValueError, ValidationError):
        raise HTTPException(
            502, "Invalid audio service response."
        )

    # Ensure the question is still active after inference.
    interview = owned_interview(
        interview_id, user, db
    )

    require_scheduled(interview)

    messages = get_messages(db, interview.id)

    if (
        not messages
        or messages[-1].speaker != "interviewer"
        or str(messages[-1].id) != question_id
    ):
        raise HTTPException(
            409, "The active question has changed."
        )

    return result


# Authenticated question text-to-speech

import re
import io
import wave

from fastapi.responses import Response


@router.get(
    "/{interview_id}/questions/{question_id}/audio",
    response_class=Response,
    responses={
        200: {
            "content": {"audio/wav": {}},
            "description": "Spoken interview question"
        }
    }
)
def speak_question(
    interview_id: str,
    question_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    interview = owned_interview(
        interview_id, user, db
    )

    require_scheduled(interview)

    if not interview.started_at:
        raise HTTPException(
            409, "Start the interview first."
        )

    messages = get_messages(db, interview.id)

    if (
        not messages
        or messages[-1].speaker != "interviewer"
        or str(messages[-1].id) != question_id
    ):
        raise HTTPException(
            409, "Question already answered or invalid."
        )

    text = messages[-1].text.strip()

    # Remove internal topic labels from spoken questions.
    text = re.sub(
        r"^\[[^\]]+\]\s*", "", text
    ).strip()

    if not text or len(text) > 2000:
        raise HTTPException(
            422, "Question cannot be converted to speech."
        )

    # Release the database transaction before inference.
    db.rollback()

    try:
        with httpx.Client(
            timeout=httpx.Timeout(
                60.0, connect=5.0
            )
        ) as client:

            response = client.post(
                f"{AUDIO_SERVICE_URL}/synthesize",
                json={"text": text}
            )

    except httpx.TimeoutException:
        raise HTTPException(
            504, "Speech generation timed out."
        )

    except httpx.RequestError:
        raise HTTPException(
            503,
            "Voice service unavailable. "
            "Please read the question instead."
        )

    if response.status_code != 200:
        logger.warning(
            "TTS service returned status %s",
            response.status_code
        )

        raise HTTPException(
            502, "Unable to generate question audio."
        )

    audio = response.content

    if (
        len(audio) <= 44
        or len(audio) > 20 * 1024 * 1024
        or not response.headers.get(
            "content-type", ""
        ).startswith("audio/wav")
    ):
        raise HTTPException(
            502, "Invalid speech service response."
        )

    try:
        with wave.open(io.BytesIO(audio), "rb") as wav:
            if wav.getnframes() <= 0:
                raise ValueError("Empty audio")
    except (wave.Error, EOFError, ValueError):
        raise HTTPException(
            502, "Invalid generated WAV audio."
        )

    # Recheck the active question after inference.
    interview = owned_interview(
        interview_id, user, db
    )

    require_scheduled(interview)

    messages = get_messages(db, interview.id)

    if (
        not messages
        or messages[-1].speaker != "interviewer"
        or str(messages[-1].id) != question_id
    ):
        raise HTTPException(
            409, "The active question has changed."
        )

    return Response(
        content=audio,
        media_type="audio/wav",
        headers={
            "Cache-Control": "no-store"
        }
    )
