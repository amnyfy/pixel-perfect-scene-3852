import unittest

from passive_session_policy import (
    PassiveSessionStore,
    MAX_AGE,
)


class PassiveSessionTests(unittest.TestCase):

    def setUp(self):
        self.now = 100.0

        self.store = PassiveSessionStore(
            clock=lambda: self.now,
            capacity=2,
        )

    def record(self, ready=True, user="u1", session="i1"):
        return self.store.record(
            user, session, ready
        )

    def advance(self, seconds=1.0):
        self.now += seconds

    def qualify(self):
        self.record()
        self.advance()
        self.record()
        self.advance()
        return self.record()

    def test_initial_not_ready(self):
        self.assertFalse(
            self.store.ready("u1", "i1")
        )

    def test_first_observation(self):
        self.assertFalse(self.record())

    def test_second_observation(self):
        self.record()
        self.advance()
        self.assertFalse(self.record())

    def test_three_observations(self):
        self.assertTrue(self.qualify())

    def test_ready_lookup(self):
        self.qualify()
        self.assertTrue(
            self.store.ready("u1", "i1")
        )

    def test_rapid_observations(self):
        for _ in range(10):
            self.assertFalse(self.record())

    def test_negative_resets(self):
        self.qualify()
        self.assertFalse(self.record(False))
        self.assertFalse(
            self.store.ready("u1", "i1")
        )

    def test_negative_requires_requalification(self):
        self.qualify()
        self.record(False)
        self.advance()
        self.assertFalse(self.record())

    def test_expiration(self):
        self.qualify()
        self.advance(MAX_AGE + 1)

        self.assertFalse(
            self.store.ready("u1", "i1")
        )

    def test_expiration_resets_count(self):
        self.qualify()
        self.advance(MAX_AGE + 1)
        self.assertFalse(self.record())

    def test_account_isolation(self):
        self.qualify()
        self.assertFalse(
            self.store.ready("u2", "i1")
        )

    def test_interview_isolation(self):
        self.qualify()
        self.assertFalse(
            self.store.ready("u1", "i2")
        )

    def test_explicit_clear(self):
        self.qualify()
        self.store.clear("u1", "i1")
        self.assertFalse(
            self.store.ready("u1", "i1")
        )

    def test_clear_other_account(self):
        self.qualify()
        self.store.clear("u2", "i1")
        self.assertTrue(
            self.store.ready("u1", "i1")
        )

    def test_capacity(self):
        self.record(session="i1")
        self.record(session="i2")
        self.record(session="i3")

        self.assertEqual(
            len(self.store.states), 2
        )

    def test_expired_capacity_reclaimed(self):
        self.record(session="i1")
        self.record(session="i2")

        self.advance(MAX_AGE + 1)

        self.record(session="i3")

        self.assertEqual(
            len(self.store.states), 1
        )

    def test_invalid_boolean(self):
        for value in (1, "true", None):
            with self.assertRaises(ValueError):
                self.record(value)

    def test_clock_reversal(self):
        self.qualify()
        self.now -= 5

        self.assertFalse(
            self.store.ready("u1", "i1")
        )

    def test_bounded_observation_count(self):
        self.qualify()

        for _ in range(20):
            self.advance()
            self.record()

        state = self.store.states[("u1", "i1")]

        self.assertEqual(state.count, 3)

    def test_rapid_requests_do_not_extend_freshness(self):
        self.qualify()

        original = self.store.states[
            ("u1", "i1")
        ].observed_at

        self.advance(0.1)
        self.record()

        self.assertEqual(
            self.store.states[
                ("u1", "i1")
            ].observed_at,
            original,
        )


if __name__ == "__main__":
    unittest.main()
