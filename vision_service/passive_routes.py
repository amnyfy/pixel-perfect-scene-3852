"""Experimental camera readiness endpoint."""

from contextlib import asynccontextmanager
import time

from fastapi import (
    APIRouter,
    File,
    HTTPException,
    UploadFile,
)

from passive_detector import PassiveDetector


detector = None


@asynccontextmanager
async def lifespan(app):
    global detector

    detector = PassiveDetector()

    try:
        yield
    finally:
        detector.close()
        detector = None


router = APIRouter(lifespan=lifespan)


@router.get("/passive/health")
def passive_health():
    return {
        "status": (
            "ok" if detector is not None
            else "unavailable"
        ),
        "engine": "passive-camera-readiness",
        "identity_verification": False,
        "validated_liveness": False,
    }


@router.post("/passive/observe")
def observe(file: UploadFile = File(...)):
    if detector is None:
        raise HTTPException(
            status_code=503,
            detail="Passive detector unavailable.",
        )

    if file.content_type not in {
        "image/jpeg",
        "image/png",
    }:
        raise HTTPException(
            status_code=415,
            detail="Unsupported image format.",
        )

    limit = 1024 * 1024
    data = file.file.read(limit + 1)

    if len(data) > limit:
        raise HTTPException(
            status_code=413,
            detail="Image exceeds 1 MB.",
        )

    if not data:
        raise HTTPException(
            status_code=422,
            detail="Empty image.",
        )

    signature = (
        bytes.fromhex("ffd8ff")
        if file.content_type == "image/jpeg"
        else bytes.fromhex("89504e470d0a1a0a")
    )

    if not data.startswith(signature):
        raise HTTPException(
            status_code=422,
            detail="Invalid image signature.",
        )

    started = time.perf_counter()

    try:
        result = detector.detect(data)
    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail="Invalid image.",
        ) from error

    result["processing_time_ms"] = round(
        (time.perf_counter() - started) * 1000,
        2,
    )

    return result
