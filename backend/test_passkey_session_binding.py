import unittest

from passkey_api import (
    grants,
    record_grant,
    passkey_authenticated,
    invalidate_grants,
)


class SessionBindingTests(unittest.TestCase):

    def setUp(self):
        grants.clear()

    def tearDown(self):
        grants.clear()

    def test_same_login_token(self):
        record_grant("u", "i", "c", "token1")

        self.assertTrue(
            passkey_authenticated(
                "u", "i", "c", "token1"
            )
        )

    def test_different_login_token(self):
        record_grant("u", "i", "c", "token1")

        self.assertFalse(
            passkey_authenticated(
                "u", "i", "c", "token2"
            )
        )

    def test_missing_login_token(self):
        record_grant("u", "i", "c", "token1")

        self.assertFalse(
            passkey_authenticated(
                "u", "i", "c"
            )
        )

    def test_interview_invalidation(self):
        record_grant("u", "i1", "c", "t")
        record_grant("u", "i2", "c", "t")

        invalidate_grants("u", "i1")

        self.assertFalse(
            passkey_authenticated(
                "u", "i1", "c", "t"
            )
        )

        self.assertTrue(
            passkey_authenticated(
                "u", "i2", "c", "t"
            )
        )

    def test_account_invalidation(self):
        record_grant("u", "i1", "c", "t")
        record_grant("u", "i2", "c", "t")

        invalidate_grants("u")

        self.assertEqual(len(grants), 0)

    def test_other_account_preserved(self):
        record_grant("u1", "i", "c", "t")
        record_grant("u2", "i", "c", "t")

        invalidate_grants("u1")

        self.assertTrue(
            passkey_authenticated(
                "u2", "i", "c", "t"
            )
        )


if __name__ == "__main__":
    unittest.main()
