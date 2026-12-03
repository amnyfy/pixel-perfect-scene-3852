import unittest

import numpy as np

from passive_quality import (
    assess_quality,
    assess_face_size,
)

from passive_observation import (
    FrameObservationWindow,
)


class PassiveQualityTests(unittest.TestCase):

    def image(self, value):
        return np.full(
            (480, 640, 3),
            value,
            dtype=np.uint8,
        )

    def test_dark_image(self):
        result = assess_quality(self.image(10))
        self.assertIn(
            "too_dark", result["issues"]
        )
        self.assertFalse(result["quality_ok"])

    def test_bright_image(self):
        result = assess_quality(self.image(250))
        self.assertIn(
            "too_bright", result["issues"]
        )

    def test_uniform_image(self):
        result = assess_quality(self.image(128))
        self.assertIn(
            "too_blurry", result["issues"]
        )

    def test_sharp_synthetic_image(self):
        image = self.image(80)
        image[:, ::2] = 180

        result = assess_quality(image)

        self.assertTrue(result["quality_ok"])

    def test_invalid_type(self):
        with self.assertRaises(ValueError):
            assess_quality(None)

    def test_invalid_dimensions(self):
        with self.assertRaises(ValueError):
            assess_quality(
                np.zeros(
                    (10, 10, 3),
                    dtype=np.uint8,
                )
            )

    def test_invalid_channels(self):
        with self.assertRaises(ValueError):
            assess_quality(
                np.zeros(
                    (480, 640),
                    dtype=np.uint8,
                )
            )

    def test_invalid_dtype(self):
        with self.assertRaises(ValueError):
            assess_quality(
                np.zeros(
                    (480, 640, 3),
                    dtype=np.float32,
                )
            )

    def test_face_too_far(self):
        self.assertEqual(
            assess_face_size(0.08),
            "too_far",
        )

    def test_face_too_close(self):
        self.assertEqual(
            assess_face_size(0.95),
            "too_close",
        )

    def test_face_acceptable(self):
        self.assertEqual(
            assess_face_size(0.35),
            "acceptable",
        )

    def test_invalid_face_width(self):
        for value in (
            -0.1, 1.1,
            float("nan"),
            float("inf"),
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    assess_face_size(value)


class FrameObservationTests(unittest.TestCase):

    def test_first_frame(self):
        window = FrameObservationWindow()
        self.assertTrue(window.observe(b"frame1"))

    def test_duplicate_frame(self):
        window = FrameObservationWindow()
        window.observe(b"frame1")

        self.assertFalse(window.observe(b"frame1"))
        self.assertEqual(window.distinct_count, 1)

    def test_distinct_frames(self):
        window = FrameObservationWindow()

        self.assertTrue(window.observe(b"frame1"))
        self.assertTrue(window.observe(b"frame2"))

        self.assertEqual(window.distinct_count, 2)

    def test_bounded_capacity(self):
        window = FrameObservationWindow(3)

        for i in range(10):
            window.observe(str(i).encode())

        self.assertEqual(window.distinct_count, 3)

    def test_reset(self):
        window = FrameObservationWindow()
        window.observe(b"frame1")
        window.reset()

        self.assertEqual(window.distinct_count, 0)
        self.assertTrue(window.observe(b"frame1"))

    def test_empty_frame(self):
        with self.assertRaises(ValueError):
            FrameObservationWindow().observe(b"")

    def test_oversized_frame(self):
        with self.assertRaises(ValueError):
            FrameObservationWindow().observe(
                b"x" * (1024 * 1024 + 1)
            )

    def test_invalid_capacity(self):
        for capacity in (0, 1, 65):
            with self.assertRaises(ValueError):
                FrameObservationWindow(capacity)


if __name__ == "__main__":
    unittest.main()
