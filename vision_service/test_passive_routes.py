import unittest

import cv2
import numpy as np

from fastapi.testclient import TestClient
from main import app


class PassiveRouteTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.context = TestClient(app)
        cls.client = cls.context.__enter__()
        cls.addClassCleanup(
            cls.context.__exit__, None, None, None
        )

    def upload(
        self,
        data,
        content_type="image/jpeg",
    ):
        return self.client.post(
            "/passive/observe",
            files={
                "file": (
                    "frame.jpg",
                    data,
                    content_type,
                )
            },
        )

    def blank(self):
        image = np.full(
            (480, 640, 3),
            128,
            dtype=np.uint8,
        )

        ok, encoded = cv2.imencode(
            ".jpg", image
        )

        self.assertTrue(ok)
        return encoded.tobytes()

    def test_passive_health(self):
        response = self.client.get(
            "/passive/health"
        )

        self.assertEqual(
            response.status_code, 200
        )

        self.assertEqual(
            response.json()["status"], "ok"
        )

    def test_existing_health(self):
        response = self.client.get("/health")

        self.assertEqual(
            response.status_code, 200
        )

        self.assertEqual(
            response.json()["status"], "ok"
        )

    def test_blank_frame(self):
        response = self.upload(self.blank())

        self.assertEqual(
            response.status_code, 200
        )

        result = response.json()

        self.assertEqual(
            result["face_count"], 0
        )

        self.assertFalse(
            result["camera_ready"]
        )

    def test_no_identity_claim(self):
        result = self.upload(
            self.blank()
        ).json()

        self.assertFalse(
            result["identity_verified"]
        )

    def test_no_liveness_claim(self):
        result = self.upload(
            self.blank()
        ).json()

        self.assertFalse(
            result["liveness_verified"]
        )

    def test_empty_image(self):
        self.assertEqual(
            self.upload(b"").status_code,
            422,
        )

    def test_invalid_signature(self):
        self.assertEqual(
            self.upload(b"invalid").status_code,
            422,
        )

    def test_invalid_format(self):
        self.assertEqual(
            self.upload(
                b"invalid",
                "text/plain",
            ).status_code,
            415,
        )

    def test_oversized_image(self):
        self.assertEqual(
            self.upload(
                b"x" * (1024 * 1024 + 1)
            ).status_code,
            413,
        )

    def test_missing_file(self):
        response = self.client.post(
            "/passive/observe"
        )

        self.assertEqual(
            response.status_code, 422
        )

    def test_existing_face_detection(self):
        response = self.client.post(
            "/detect",
            files={
                "file": (
                    "frame.jpg",
                    self.blank(),
                    "image/jpeg",
                )
            },
        )

        self.assertEqual(
            response.status_code, 200
        )

        self.assertEqual(
            response.json()["status"],
            "no_face",
        )

    def test_existing_movement_detection(self):
        response = self.client.post(
            "/movement",
            files={
                "file": (
                    "frame.jpg",
                    self.blank(),
                    "image/jpeg",
                )
            },
        )

        self.assertEqual(
            response.status_code, 200
        )

        self.assertEqual(
            response.json()["face_count"], 0
        )


if __name__ == "__main__":
    unittest.main()
