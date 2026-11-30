import unittest

from face_observation_policy import (
    FaceObservationStore,
    FACE_MAX_AGE,
)


class FaceObservationTests(unittest.TestCase):
    def setUp(self):
        self.now = 100.0
        self.store = FaceObservationStore(
            clock=lambda: self.now
        )

    def record(self, status):
        self.store.record("user1", "interview1", status)

    def ready(self):
        return self.store.ready("user1", "interview1")

    def test_missing_observation(self):
        self.assertFalse(self.ready())

    def test_single_face(self):
        self.record("single_face")
        self.assertTrue(self.ready())

    def test_no_face(self):
        self.record("no_face")
        self.assertFalse(self.ready())

    def test_multiple_faces(self):
        self.record("multiple_faces")
        self.assertFalse(self.ready())

    def test_unavailable(self):
        self.record("unavailable")
        self.assertFalse(self.ready())

    def test_expired(self):
        self.record("single_face")
        self.now += FACE_MAX_AGE + 1
        self.assertFalse(self.ready())

    def test_fresh_boundary(self):
        self.record("single_face")
        self.now += FACE_MAX_AGE
        self.assertTrue(self.ready())

    def test_account_isolation(self):
        self.record("single_face")
        self.assertFalse(
            self.store.ready("user2", "interview1")
        )

    def test_interview_isolation(self):
        self.record("single_face")
        self.assertFalse(
            self.store.ready("user1", "interview2")
        )

    def test_invalid_status(self):
        with self.assertRaises(ValueError):
            self.record("invalid")

    def test_clear(self):
        self.record("single_face")
        self.store.clear("user1", "interview1")
        self.assertFalse(self.ready())

    def test_negative_observation_revokes_ready(self):
        self.record("single_face")
        self.record("no_face")
        self.assertFalse(self.ready())

    def test_recovery(self):
        self.record("multiple_faces")
        self.record("single_face")
        self.assertTrue(self.ready())

    def test_fresh_observation_renews_expiry(self):
        self.record("single_face")
        self.now += 8
        self.record("single_face")
        self.now += 8
        self.assertTrue(self.ready())

    def test_clock_anomaly(self):
        self.record("single_face")
        self.now -= 1
        self.assertFalse(self.ready())


if __name__ == "__main__":
    unittest.main()
