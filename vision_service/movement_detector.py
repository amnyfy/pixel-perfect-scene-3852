from pathlib import Path
from threading import Lock

import cv2
import mediapipe as mp
import numpy as np


class MovementDetector:
    def __init__(self):
        model = (
            Path(__file__).parent
            / "models"
            / "face_landmarker.task"
        )

        if not model.is_file():
            raise RuntimeError("Face Landmarker model missing.")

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

    def detect(self, data: bytes) -> dict:
        image = cv2.imdecode(
            np.frombuffer(data, dtype=np.uint8),
            cv2.IMREAD_COLOR,
        )

        if image is None:
            raise ValueError("Invalid image.")

        height, width = image.shape[:2]

        if not (
            100 <= width <= 1920
            and 100 <= height <= 1080
        ):
            raise ValueError("Invalid image dimensions.")

        rgb = np.ascontiguousarray(
            cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        )

        frame = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb,
        )

        with self.lock:
            result = self.detector.detect(frame)

        faces = result.face_landmarks

        if len(faces) != 1:
            return {
                "face_count": len(faces),
                "movement": "unavailable",
            }

        points = faces[0]

        left = points[234].x
        right = points[454].x
        nose = points[1].x

        width = abs(right - left)

        if width < 0.05:
            return {
                "face_count": 1,
                "movement": "unavailable",
            }

        center = (left + right) / 2
        offset = (nose - center) / width

        if offset < -0.12:
            movement = "image_left"
        elif offset > 0.12:
            movement = "image_right"
        elif abs(offset) <= 0.07:
            movement = "forward"
        else:
            movement = "transition"

        return {
            "face_count": 1,
            "movement": movement,
        }
