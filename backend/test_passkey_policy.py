import unittest

from passkey_policy import ChallengeStore


class ChallengeTests(unittest.TestCase):

    def setUp(self):
        self.now = 100.0

        self.store = ChallengeStore(
            ttl=120,
            capacity=2,
            clock=lambda: self.now,
        )

    def test_challenge_length(self):
        self.assertEqual(
            len(self.store.issue("a")), 32
        )

    def test_random_challenges(self):
        self.assertNotEqual(
            self.store.issue("a"),
            self.store.issue("a"),
        )

    def test_valid_consumption(self):
        value = self.store.issue("a")

        self.assertEqual(
            self.store.consume("a"), value
        )

    def test_replay_rejected(self):
        self.store.issue("a")
        self.store.consume("a")

        self.assertIsNone(
            self.store.consume("a")
        )

    def test_expired_challenge(self):
        self.store.issue("a")
        self.now += 121

        self.assertIsNone(
            self.store.consume("a")
        )

    def test_account_isolation(self):
        self.store.issue(
            ("user1", "register")
        )

        self.assertIsNone(
            self.store.consume(
                ("user2", "register")
            )
        )

    def test_operation_isolation(self):
        self.store.issue(
            ("user1", "register")
        )

        self.assertIsNone(
            self.store.consume(
                ("user1", "authenticate")
            )
        )

    def test_interview_isolation(self):
        self.store.issue(
            ("user1", "authenticate", "i1")
        )

        self.assertIsNone(
            self.store.consume(
                ("user1", "authenticate", "i2")
            )
        )

    def test_capacity(self):
        self.store.issue("a")
        self.store.issue("b")

        with self.assertRaises(RuntimeError):
            self.store.issue("c")

    def test_expired_capacity_reclaimed(self):
        self.store.issue("a")
        self.store.issue("b")

        self.now += 121

        self.store.issue("c")

        self.assertEqual(
            len(self.store.entries), 1
        )

    def test_missing_challenge(self):
        self.assertIsNone(
            self.store.consume("missing")
        )

    def test_replaced_challenge(self):
        old = self.store.issue("a")
        new = self.store.issue("a")

        self.assertNotEqual(old, new)

        self.assertEqual(
            self.store.consume("a"), new
        )


if __name__ == "__main__":
    unittest.main()
