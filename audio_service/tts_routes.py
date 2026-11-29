import logging

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field

from tts import (
    synthesize,
    voice_loaded,
    MAX_TEXT_LENGTH
)

logger = logging.getLogger("interview-tts")

router = APIRouter(tags=["Text to Speech"])


class SpeechRequest(BaseModel):
    text: str = Field(
        min_length=1,
        max_length=MAX_TEXT_LENGTH
    )


@router.post(
    "/synthesize",
    response_class=Response,
    responses={
        200: {
            "content": {
                "audio/wav": {}
            },
            "description": "Generated speech"
        }
    }
)
def generate_speech(data: SpeechRequest):

    if not voice_loaded():
        raise HTTPException(
            503, "Voice model unavailable."
        )

    try:
        audio = synthesize(data.text)

    except ValueError as error:
        raise HTTPException(422, str(error))

    except Exception:
        logger.exception("Speech generation failed")

        raise HTTPException(
            500, "Unable to generate speech."
        )

    return Response(
        content=audio,
        media_type="audio/wav",
        headers={
            "Cache-Control": "no-store"
        }
    )
