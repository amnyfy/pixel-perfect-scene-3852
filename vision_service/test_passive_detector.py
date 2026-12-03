import unittest

import cv2
import numpy as np

from passive_detector import PassiveDetector


class PassiveDetectorTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.detector = PassiveDetector()

    @classmethod
    def tearDownClass(cls):
        cls.detector.close()

    def encode(self, image):
        success, encoded = cv2.imencode(
            ".jpg", image
        )

        self.assertTrue(success)
        return encoded.tobytes()

    def image(self, value=128):
        return np.full(
            (480, 640, 3),
            value,
            dtype=np.uint8,
        )

    def test_blank_frame(self):
        result = self.detector.detect(
            self.encode(self.image())
        )

        self.assertEqual(result["face_count"], 0)
        self.assertFalse(result["camera_ready"])
        self.assertIn("no_face", result["issues"])

    def test_dark_frame(self):
        result = self.detector.detect(
            self.encode(self.image(10))
        )

        self.assertIn("too_dark", result["issues"])
        self.assertFalse(result["camera_ready"])

    def test_bright_frame(self):
        result = self.detector.detect(
            self.encode(self.image(250))
        )

        self.assertIn("too_bright", result["issues"])

    def test_blurry_frame(self):
        result = self.detector.detect(
            self.encode(self.image())
        )

        self.assertIn("too_blurry", result["issues"])

    def test_empty_image(self):
        with self.assertRaises(ValueError):
            self.detector.detect(b"")

    def test_invalid_image(self):
        with self.assertRaises(ValueError):
            self.detector.detect(b"invalid")

    def test_oversized_image(self):
        with self.assertRaises(ValueError):
            self.detector.detect(
                b"x" * (1024 * 1024 + 1)
            )

    def test_small_dimensions(self):
        image = np.zeros(
            (50, 50, 3),
            dtype=np.uint8,
        )

        with self.assertRaises(ValueError):
            self.detector.detect(self.encode(image))

    def test_no_identity_claim(self):
        result = self.detector.detect(
            self.encode(self.image())
        )

        self.assertFalse(
            result["identity_verified"]
        )

    def test_no_liveness_claim(self):
        result = self.detector.detect(
            self.encode(self.image())
        )

        self.assertFalse(
            result["liveness_verified"]
        )

    def test_no_biometric_output(self):
        result = self.detector.detect(
            self.encode(self.image())
        )

        self.assertEqual(
            set(result),
            {
                "face_count",
                "face_size",
                "brightness",
                "sharpness",
                "camera_ready",
                "issues",
                "identity_verified",
                "liveness_verified",
            },
        )


if __name__ == "__main__":
    unittest.main()
