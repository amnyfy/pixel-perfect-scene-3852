import time
import unittest
import uuid

from unittest.mock import patch

import jwt
import security


TEST_KEY = "synthetic-unit-test-key-" * 4


class JWTHardeningTests(unittest.TestCase):

    def setUp(self):
        self.key_patch = patch.object(
            security, "SECRET_KEY", TEST_KEY
        )

        self.key_patch.start()
        self.addCleanup(self.key_patch.stop)

        self.user_id = str(uuid.uuid4())
        now = int(time.time())

        self.payload = {
            "sub": self.user_id,
            "iat": now,
            "exp": now + 600,
            "iss": "interview-ai",
            "aud": "interview-ai-api",
        }

    def token(self, **changes):
        payload = {
            **self.payload,
            **changes,
        }

        return jwt.encode(
            payload,
            TEST_KEY,
            algorithm="HS256",
        )

    def assert_rejected(self, token):
        with self.assertRaises(jwt.InvalidTokenError):
            security.decode_access_token(token)

    def test_valid_token(self):
        self.assertEqual(
            security.decode_access_token(self.token()),
            self.user_id,
        )

    def test_generated_token(self):
        token = security.create_access_token(
            self.user_id
        )

        self.assertEqual(
            security.decode_access_token(token),
            self.user_id,
        )

    def test_expired_token(self):
        now = int(time.time())

        self.assert_rejected(
            self.token(
                iat=now - 600,
                exp=now - 60,
            )
        )

    def test_wrong_signature(self):
        token = jwt.encode(
            self.payload,
            "different-test-key-" * 4,
            algorithm="HS256",
        )

        self.assert_rejected(token)

    def test_wrong_algorithm(self):
        token = jwt.encode(
            self.payload,
            TEST_KEY,
            algorithm="HS384",
        )

        self.assert_rejected(token)

    def test_unsigned_token(self):
        token = jwt.encode(
            self.payload,
            key="",
            algorithm="none",
        )

        self.assert_rejected(token)

    def test_wrong_issuer(self):
        self.assert_rejected(
            self.token(iss="wrong-issuer")
        )

    def test_wrong_audience(self):
        self.assert_rejected(
            self.token(aud="wrong-audience")
        )

    def test_array_audience(self):
        self.assert_rejected(
            self.token(aud=["interview-ai-api"])
        )

    def test_missing_claims(self):
        for claim in self.payload:
            with self.subTest(claim=claim):
                payload = self.payload.copy()
                del payload[claim]

                self.assert_rejected(
                    jwt.encode(
                        payload,
                        TEST_KEY,
                        algorithm="HS256",
                    )
                )

    def test_invalid_subjects(self):
        for subject in (
            "", " ", "x" * 37,
            123, None, [], {},
            "invalid subject",
            " invalid",
        ):
            with self.subTest(subject=subject):
                self.assert_rejected(
                    self.token(sub=subject)
                )

    def test_invalid_timestamp_types(self):
        now = int(time.time())

        for value in (
            str(now),
            float(now),
            True,
            None,
            [],
            {},
        ):
            with self.subTest(value=value):
                self.assert_rejected(
                    self.token(iat=value)
                )

    def test_invalid_expiration_types(self):
        now = int(time.time())

        for value in (
            str(now + 600),
            float(now + 600),
            True,
            None,
            [],
        ):
            with self.subTest(value=value):
                self.assert_rejected(
                    self.token(exp=value)
                )

    def test_future_issued_at(self):
        now = int(time.time())

        self.assert_rejected(
            self.token(
                iat=now + 300,
                exp=now + 600,
            )
        )

    def test_invalid_timestamp_order(self):
        now = int(time.time())

        self.assert_rejected(
            self.token(iat=now, exp=now)
        )

    def test_future_activation(self):
        self.assert_rejected(
            self.token(
                nbf=int(time.time()) + 300
            )
        )

    def test_invalid_activation_type(self):
        self.assert_rejected(
            self.token(nbf="1")
        )

    def test_oversized_token(self):
        self.assert_rejected("a" * 4097)

    def test_malformed_tokens(self):
        for token in (
            "", "abc", "a.b.c",
            "a.b.c.d", None, 123,
            "é.a.b",
        ):
            with self.subTest(token=token):
                self.assert_rejected(token)


if __name__ == "__main__":
    unittest.main()
