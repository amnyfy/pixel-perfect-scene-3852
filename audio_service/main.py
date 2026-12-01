from tts import load_voice, unload_voice, voice_loaded
from tts_routes import router as tts_router

import os
import time
import tempfile
import logging

from pathlib import Path
from contextlib import asynccontextmanager
from threading import Lock, BoundedSemaphore

from fastapi import FastAPI, File, UploadFile, HTTPException
from faster_whisper import WhisperModel
from bounded_decoder import (
    decode_bounded,
    AudioDurationExceeded,
)
from transcription_policy import transcription_options
from audio_validation import (
    inspect_audio,
    AudioValidationError,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("interview-audio")

MODEL_NAME = os.getenv("WHISPER_MODEL", "base.en")
DEVICE = os.getenv("WHISPER_DEVICE", "cpu")
COMPUTE_TYPE = os.getenv("WHISPER_COMPUTE_TYPE", "int8")

MAX_AUDIO_SIZE = 10 * 1024 * 1024
MAX_DURATION = 120
SAMPLE_RATE = 16000

ALLOWED_EXTENSIONS = {
    ".wav", ".webm", ".ogg", ".mp3",
    ".m4a", ".mp4", ".aac"
}

model = None
inference_lock = Lock()
transcription_slots = BoundedSemaphore(2)
TRANSCRIPTION_OPTIONS = transcription_options()


@asynccontextmanager
async def lifespan(app: FastAPI):
    global model

    logger.info("Loading Whisper model: %s", MODEL_NAME)

    model = WhisperModel(
        MODEL_NAME,
        device=DEVICE,
        compute_type=COMPUTE_TYPE,
        local_files_only=True
    )

    logger.info("Whisper model ready")

    try:
        load_voice()
        yield
    finally:
        unload_voice()
        model = None



app = FastAPI(
    title="InterviewAI Audio Service",
    version="1.0.0",
    lifespan=lifespan
)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "model": MODEL_NAME,
        "device": DEVICE,
        "compute_type": COMPUTE_TYPE,
        "transcription_profile": os.getenv(
            "WHISPER_PROFILE", "current"
        ),
        "model_loaded": model is not None,
        "tts_loaded": voice_loaded()
    }


@app.post("/transcribe")
def transcribe(file: UploadFile = File(...)):

    if model is None:
        raise HTTPException(
            status_code=503,
            detail="Speech recognition model unavailable."
        )

    suffix = Path(file.filename or "").suffix.lower()

    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail="Unsupported audio format."
        )

    data = file.file.read(MAX_AUDIO_SIZE + 1)

    if not data:
        raise HTTPException(
            status_code=400,
            detail="Audio file is empty."
        )

    if len(data) > MAX_AUDIO_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Audio file exceeds 10 MB."
        )

    if not transcription_slots.acquire(blocking=False):
        raise HTTPException(
            status_code=503,
            detail="Audio service is busy. Please retry.",
            headers={"Retry-After": "3"},
        )

    start = time.perf_counter()
    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            suffix=suffix,
            delete=False
        ) as temp:
            temp.write(data)
            temp_path = temp.name

        try:
            audio = decode_bounded(
                temp_path,
                sample_rate=SAMPLE_RATE,
                max_duration=MAX_DURATION,
            )
        except AudioDurationExceeded as exc:
            raise HTTPException(
                status_code=422,
                detail=str(exc),
            )
        except Exception:
            raise HTTPException(
                status_code=422,
                detail="Unable to decode audio."
            )

        duration = len(audio) / SAMPLE_RATE

        if duration > MAX_DURATION:
            raise HTTPException(
                status_code=422,
                detail="Audio exceeds 120 seconds."
            )

        if duration < 0.3:
            raise HTTPException(
                status_code=422,
                detail="Audio recording is too short."
            )

        try:
            metrics = inspect_audio(
                audio,
                sample_rate=SAMPLE_RATE,
            )
        except AudioValidationError as exc:
            raise HTTPException(
                status_code=422,
                detail=str(exc),
            )

        with inference_lock:
            segments, info = model.transcribe(
                audio,
                **TRANSCRIPTION_OPTIONS
            )

            transcript = " ".join(
                segment.text.strip()
                for segment in segments
            ).strip()

        if not transcript:
            raise HTTPException(
                status_code=422,
                detail="No speech detected. Please record again."
            )

        return {
            "transcript": transcript,
            "language": info.language,
            "duration": round(duration, 2),
            "audio_quality": {
                "rms_dbfs": metrics.rms_dbfs,
                "peak": metrics.peak,
                "clipping_ratio": metrics.clipping_ratio,
            },
            "processing_time": round(
                time.perf_counter() - start, 2
            )
        }

    except HTTPException:
        raise

    except Exception:
        logger.exception("Transcription failed")

        raise HTTPException(
            status_code=500,
            detail="Audio transcription failed."
        )

    finally:
        try:
            if temp_path:
                Path(temp_path).unlink(missing_ok=True)
        finally:
            transcription_slots.release()


app.include_router(tts_router)
