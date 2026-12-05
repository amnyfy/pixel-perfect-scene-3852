import unittest

from passive_request_policy import (
    PassiveRequestCoordinator,
)

from passive_session_policy import (
    PassiveSessionStore,
)


class PassiveRequestTests(unittest.TestCase):

    def setUp(self):
        self.store = PassiveRequestCoordinator(
            capacity=2
        )

    def test_first_request(self):
        with self.store.acquire("a") as accepted:
            self.assertTrue(accepted)

    def test_concurrent_request_rejected(self):
        with self.store.acquire("a"):
            with self.store.acquire("a") as accepted:
                self.assertFalse(accepted)

    def test_other_session_allowed(self):
        with self.store.acquire("a"):
            with self.store.acquire("b") as accepted:
                self.assertTrue(accepted)

    def test_request_capacity(self):
        with self.store.acquire("a"):
            with self.store.acquire("b"):
                with self.store.acquire("c") as accepted:
                    self.assertFalse(accepted)

    def test_request_release(self):
        with self.store.acquire("a"):
            pass

        with self.store.acquire("a") as accepted:
            self.assertTrue(accepted)

    def test_exception_releases_request(self):
        with self.assertRaises(RuntimeError):
            with self.store.acquire("a"):
                raise RuntimeError()

        with self.store.acquire("a") as accepted:
            self.assertTrue(accepted)

    def test_duplicate_frame(self):
        self.assertTrue(
            self.store.distinct("a", b"frame")
        )

        self.assertFalse(
            self.store.distinct("a", b"frame")
        )

    def test_different_frames(self):
        self.assertTrue(
            self.store.distinct("a", b"one")
        )

        self.assertTrue(
            self.store.distinct("a", b"two")
        )

    def test_frame_account_isolation(self):
        self.store.distinct("a", b"frame")

        self.assertTrue(
            self.store.distinct("b", b"frame")
        )

    def test_bounded_history(self):
        for i in range(20):
            self.store.distinct(str(i), b"frame")

        self.assertLessEqual(
            len(self.store.history), 2
        )

    def test_bounded_frame_window(self):
        for i in range(30):
            self.store.distinct(
                "a", str(i).encode()
            )

        self.assertEqual(
            len(self.store.history["a"][1]),
            16,
        )

    def test_clear_user(self):
        sessions = PassiveSessionStore()

        sessions.record("a", "i1", True)
        sessions.record("a", "i2", True)
        sessions.record("b", "i3", True)

        sessions.clear_user("a")

        self.assertEqual(
            set(sessions.states),
            {("b", "i3")},
        )


if __name__ == "__main__":
    unittest.main()
