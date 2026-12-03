import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, HTTPException, UploadFile

import os

# Configure OpenCV before importing its consumers.
os.environ["OPENCV_IO_MAX_IMAGE_WIDTH"] = "1920"
os.environ["OPENCV_IO_MAX_IMAGE_HEIGHT"] = "1080"
os.environ["OPENCV_IO_MAX_IMAGE_PIXELS"] = "2073600"

from face_detector import FaceDetector
from movement_detector import MovementDetector
import cv2


MAX_IMAGE_SIZE = 1024 * 1024

detector = None
movement_detector = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global detector, movement_detector

    detector = FaceDetector()

    print("PASS: OpenCV face detector loaded.")

    try:
        movement_detector = MovementDetector()

        print("PASS: MediaPipe movement detector loaded.")

        yield

    finally:
        if movement_detector is not None:
            movement_detector.close()

        movement_detector = None
        detector = None


app = FastAPI(
    title="InterviewAI Vision Service",
    version="2.0.0",
    lifespan=lifespan,
)


@app.get("/health")
def health():
    ready = (
        detector is not None
        and movement_detector is not None
    )

    return {
        "service": "vision",
        "status": "ok" if ready else "unavailable",
        "detector_loaded": detector is not None,
        "movement_loaded": movement_detector is not None,
        "engine": "mediapipe-face-landmarker",
        "movement_engine": "mediapipe-face-landmarker",
        "version": "2.0.0",
    }


def read_image(file: UploadFile) -> bytes:
    if file.content_type not in {
        "image/jpeg",
        "image/png",
    }:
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

    if file.content_type == "image/jpeg":
        valid_signature = data.startswith(
            bytes.fromhex("ffd8ff")
        )
    else:
        valid_signature = data.startswith(
            bytes.fromhex("89504e470d0a1a0a")
        )

    if not valid_signature:
        raise HTTPException(
            status_code=422,
            detail="Invalid image signature.",
        )

    return data


@app.post("/detect")
def detect_faces(file: UploadFile = File(...)):
    if movement_detector is None:
        raise HTTPException(
            status_code=503,
            detail="Face detector unavailable.",
        )

    data = read_image(file)

    started = time.perf_counter()

    try:
        observation = movement_detector.detect(data)

        count = observation["face_count"]

        result = {
            "face_count": count,
            "status": (
                "no_face" if count == 0
                else "single_face" if count == 1
                else "multiple_faces"
            ),
        }

    except (ValueError, cv2.error) as error:
        raise HTTPException(
            status_code=422,
            detail="Invalid or unsupported image.",
        )

    result["processing_time_ms"] = round(
        (time.perf_counter() - started) * 1000,
        2,
    )

    return result


@app.post("/movement")
def detect_movement(file: UploadFile = File(...)):
    if movement_detector is None:
        raise HTTPException(
            status_code=503,
            detail="Movement detector unavailable.",
        )

    data = read_image(file)

    started = time.perf_counter()

    try:
        result = movement_detector.detect(data)

    except (ValueError, cv2.error) as error:
        raise HTTPException(
            status_code=422,
            detail="Invalid or unsupported image.",
        )

    result["processing_time_ms"] = round(
        (time.perf_counter() - started) * 1000,
        2,
    )

    return result


# Experimental passive camera readiness endpoints.
from passive_routes import router as passive_router

app.include_router(passive_router)
