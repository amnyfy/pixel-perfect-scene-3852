from threading import Lock

import cv2
import numpy as np


class FaceDetector:
    def __init__(self):
        cascade_path = (
            cv2.data.haarcascades
            + "haarcascade_frontalface_default.xml"
        )

        self.detector = cv2.CascadeClassifier(cascade_path)

        if self.detector.empty():
            raise RuntimeError("Unable to load face detector.")

        self.lock = Lock()

    def detect(self, image_bytes: bytes) -> dict:
        if not image_bytes:
            raise ValueError("Empty image.")

        array = np.frombuffer(image_bytes, dtype=np.uint8)

        image = cv2.imdecode(array, cv2.IMREAD_COLOR)

        if image is None:
            raise ValueError("Invalid image.")

        height, width = image.shape[:2]

        if width < 100 or height < 100:
            raise ValueError("Image resolution is too small.")

        if width > 1920 or height > 1080:
            raise ValueError("Image resolution is too large.")

        if width > 640:
            scale = 640 / width

            image = cv2.resize(
                image,
                (640, int(height * scale))
            )

        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        gray = cv2.equalizeHist(gray)

        with self.lock:
            faces = self.detector.detectMultiScale(
                gray,
                scaleFactor=1.1,
                minNeighbors=5,
                minSize=(45, 45),
            )

        count = len(faces)

        if count == 0:
            status = "no_face"
        elif count == 1:
            status = "single_face"
        else:
            status = "multiple_faces"

        return {
            "face_count": count,
            "status": status,
            "face_present": count > 0,
            "single_face": count == 1,
        }
