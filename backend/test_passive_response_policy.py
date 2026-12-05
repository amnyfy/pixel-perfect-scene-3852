import unittest

from pydantic import ValidationError

from passive_response_policy import PassiveObservation

from request_limits import (
    get_body_limit,
    DEFAULT_LIMIT,
    PASSIVE_IMAGE_BODY_LIMIT,
)

from rate_limit import get_operation


class PassiveResponseTests(unittest.TestCase):

    def payload(self, **overrides):
        return {
            "face_count": 1,
            "face_size": "acceptable",
            "brightness": 120.0,
            "sharpness": 90.0,
            "camera_ready": True,
            "issues": [],
            "identity_verified": False,
            "liveness_verified": False,
            "processing_time_ms": 5.0,
            **overrides,
        }

    def validate(self, **overrides):
        return PassiveObservation.model_validate(
            self.payload(**overrides)
        )

    def test_valid_ready(self):
        self.assertTrue(
            self.validate().camera_ready
        )

    def test_valid_no_face(self):
        result = self.validate(
            face_count=0,
            face_size="unavailable",
            camera_ready=False,
            issues=["no_face"],
        )

        self.assertFalse(result.camera_ready)

    def test_valid_multiple_faces(self):
        result = self.validate(
            face_count=2,
            face_size="unavailable",
            camera_ready=False,
            issues=["multiple_faces"],
        )

        self.assertFalse(result.camera_ready)

    def test_valid_low_quality(self):
        result = self.validate(
            camera_ready=False,
            issues=["too_dark"],
            brightness=20.0,
        )

        self.assertFalse(result.camera_ready)

    def test_valid_distant_face(self):
        result = self.validate(
            face_size="too_far",
            camera_ready=False,
            issues=["too_far"],
        )

        self.assertFalse(result.camera_ready)

    def test_false_identity_claim_rejected(self):
        with self.assertRaises(ValidationError):
            self.validate(identity_verified=True)

    def test_false_liveness_claim_rejected(self):
        with self.assertRaises(ValidationError):
            self.validate(liveness_verified=True)

    def test_invalid_count_rejected(self):
        for count in (-1, 3, True, "1"):
            with self.subTest(count=count):
                with self.assertRaises(ValidationError):
                    self.validate(face_count=count)

    def test_invalid_readiness_rejected(self):
        with self.assertRaises(ValidationError):
            self.validate(face_count=0)

    def test_missing_issue_rejected(self):
        with self.assertRaises(ValidationError):
            self.validate(
                face_count=0,
                face_size="unavailable",
                camera_ready=False,
            )

    def test_unknown_issue_rejected(self):
        with self.assertRaises(ValidationError):
            self.validate(
                issues=["identity_confirmed"],
                camera_ready=False,
            )

    def test_extra_field_rejected(self):
        with self.assertRaises(ValidationError):
            self.validate(verified=True)

    def test_nonfinite_metrics_rejected(self):
        for value in (
            float("nan"),
            float("inf"),
        ):
            with self.assertRaises(ValidationError):
                self.validate(sharpness=value)

    def test_string_readiness_rejected(self):
        with self.assertRaises(ValidationError):
            self.validate(camera_ready="true")

    def test_invalid_brightness_rejected(self):
        with self.assertRaises(ValidationError):
            self.validate(brightness=256.0)

    def test_passive_upload_limit(self):
        path = (
            "/api/interviews/test/"
            "verification/passive/observe"
        )

        self.assertEqual(
            get_body_limit(path),
            PASSIVE_IMAGE_BODY_LIMIT,
        )

        self.assertGreater(
            PASSIVE_IMAGE_BODY_LIMIT,
            1024 * 1024,
        )

    def test_unrelated_upload_limit(self):
        self.assertEqual(
            get_body_limit("/unrelated"),
            DEFAULT_LIMIT,
        )

    def test_passive_rate_limit(self):
        self.assertEqual(
            get_operation(
                "POST",
                "/api/interviews/test/"
                "verification/passive/observe",
            ),
            "passive_camera",
        )


if __name__ == "__main__":
    unittest.main()
