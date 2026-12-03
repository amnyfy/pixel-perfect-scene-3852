"""Experimental passive camera readiness detector.

Does not perform identity recognition or certify
liveness. No images or facial templates are stored.
"""

import os

os.environ["OPENCV_IO_MAX_IMAGE_WIDTH"] = "1920"
os.environ["OPENCV_IO_MAX_IMAGE_HEIGHT"] = "1080"
os.environ["OPENCV_IO_MAX_IMAGE_PIXELS"] = "2073600"

from pathlib import Path
from threading import Lock

import cv2
import mediapipe as mp
import numpy as np

from passive_quality import (
    assess_quality,
    assess_face_size,
)


class PassiveDetector:

    def __init__(self):
        model = (
            Path(__file__).parent
            / "models"
            / "face_landmarker.task"
        )

        if not model.is_file():
            raise RuntimeError("Model unavailable.")

        options = mp.tasks.vision.FaceLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(
                model_asset_path=str(model)
            ),
            running_mode=mp.tasks.vision.RunningMode.IMAGE,
            num_faces=2,
            min_face_detection_confidence=0.6,
            min_face_presence_confidence=0.6,
        )

        self.detector = (
            mp.tasks.vision.FaceLandmarker
            .create_from_options(options)
        )

        self.lock = Lock()

    def close(self):
        with self.lock:
            self.detector.close()

    def detect(self, data):

        if not isinstance(data, bytes):
            raise ValueError("Invalid image.")

        if not 0 < len(data) <= 1024 * 1024:
            raise ValueError("Invalid image size.")

        if not (
            data.startswith(bytes.fromhex("ffd8ff"))
            or data.startswith(
                bytes.fromhex("89504e470d0a1a0a")
            )
        ):
            raise ValueError("Unsupported image.")

        try:
            image = cv2.imdecode(
                np.frombuffer(data, dtype=np.uint8),
                cv2.IMREAD_COLOR,
            )
        except cv2.error as error:
            raise ValueError("Invalid image.") from error

        if image is None:
            raise ValueError("Invalid image.")

        quality = assess_quality(image)

        rgb = np.ascontiguousarray(
            cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        )

        frame = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb,
        )

        with self.lock:
            result = self.detector.detect(frame)

        count = len(result.face_landmarks)

        issues = list(quality["issues"])

        face_size = "unavailable"

        if count == 0:
            issues.append("no_face")

        elif count > 1:
            issues.append("multiple_faces")

        else:
            points = result.face_landmarks[0]

            width = abs(
                points[454].x - points[234].x
            )

            if not 0 <= width <= 1:
                issues.append("face_size_unavailable")
            else:
                face_size = assess_face_size(width)

                if face_size != "acceptable":
                    issues.append(face_size)

        return {
            "face_count": count,
            "face_size": face_size,
            "brightness": quality["brightness"],
            "sharpness": quality["sharpness"],
            "camera_ready": not issues,
            "issues": issues,
            "identity_verified": False,
            "liveness_verified": False,
        }
