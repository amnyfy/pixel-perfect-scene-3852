"""Local camera quality observations.

These observations do not establish identity
or prove liveness.
"""

import cv2
import numpy as np


MIN_BRIGHTNESS = 45.0
MAX_BRIGHTNESS = 220.0
MIN_SHARPNESS = 35.0
MIN_FACE_WIDTH = 0.15
MAX_FACE_WIDTH = 0.85


def assess_quality(image):
    if not isinstance(image, np.ndarray):
        raise ValueError("Invalid image.")

    if (
        image.ndim != 3
        or image.shape[2] != 3
        or image.dtype != np.uint8
    ):
        raise ValueError("Invalid image format.")

    height, width = image.shape[:2]

    if not (
        100 <= width <= 1920
        and 100 <= height <= 1080
    ):
        raise ValueError("Invalid dimensions.")

    gray = cv2.cvtColor(
        image, cv2.COLOR_BGR2GRAY
    )

    brightness = float(gray.mean())

    sharpness = float(
        cv2.Laplacian(
            gray, cv2.CV_64F
        ).var()
    )

    issues = []

    if brightness < MIN_BRIGHTNESS:
        issues.append("too_dark")

    if brightness > MAX_BRIGHTNESS:
        issues.append("too_bright")

    if sharpness < MIN_SHARPNESS:
        issues.append("too_blurry")

    return {
        "brightness": round(brightness, 2),
        "sharpness": round(sharpness, 2),
        "quality_ok": not issues,
        "issues": issues,
    }


def assess_face_size(normalized_width):
    width = float(normalized_width)

    if not np.isfinite(width):
        raise ValueError("Invalid face width.")

    if not 0 <= width <= 1:
        raise ValueError("Invalid face width.")

    if width < MIN_FACE_WIDTH:
        return "too_far"

    if width > MAX_FACE_WIDTH:
        return "too_close"

    return "acceptable"
