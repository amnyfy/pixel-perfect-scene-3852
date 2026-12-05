import unittest

import httpx

from main import app
from passkey_api import (
    grants,
    record_grant,
    passkey_authenticated,
)


class PasskeyGrantTests(unittest.TestCase):

    def setUp(self):
        grants.clear()

    def tearDown(self):
        grants.clear()

    def test_valid_grant(self):
        record_grant("u1", "i1", "consent1")

        self.assertTrue(
            passkey_authenticated(
                "u1", "i1", "consent1"
            )
        )

    def test_other_account(self):
        record_grant("u1", "i1", "consent1")

        self.assertFalse(
            passkey_authenticated(
                "u2", "i1", "consent1"
            )
        )

    def test_other_interview(self):
        record_grant("u1", "i1", "consent1")

        self.assertFalse(
            passkey_authenticated(
                "u1", "i2", "consent1"
            )
        )

    def test_changed_consent(self):
        record_grant("u1", "i1", "consent1")

        self.assertFalse(
            passkey_authenticated(
                "u1", "i1", "consent2"
            )
        )

    def test_expired_grant(self):
        grants[("u1", "i1")] = (
            0, "consent1"
        )

        self.assertFalse(
            passkey_authenticated(
                "u1", "i1", "consent1"
            )
        )

    def test_missing_grant(self):
        self.assertFalse(
            passkey_authenticated(
                "u1", "i1", "consent1"
            )
        )


class PasskeyApiTests(
    unittest.IsolatedAsyncioTestCase
):

    async def test_authentication_required(self):

        routes = [
            ("GET", "/api/passkeys/status"),
            (
                "POST",
                "/api/passkeys/register/options",
            ),
            (
                "POST",
                "/api/passkeys/register/verify",
            ),
            (
                "POST",
                "/api/interviews/test/passkey/options",
            ),
            (
                "POST",
                "/api/interviews/test/passkey/verify",
            ),
            (
                "GET",
                "/api/interviews/test/verification/readiness",
            ),
        ]

        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://testserver",
        ) as client:

            for method, path in routes:
                with self.subTest(path=path):

                    kwargs = (
                        {"json": {"credential": {}}}
                        if method == "POST"
                        else {}
                    )

                    response = await client.request(
                        method, path, **kwargs
                    )

                    self.assertEqual(
                        response.status_code, 401
                    )

    async def test_openapi_registration(self):
        schema = app.openapi()

        paths = [
            path
            for path in schema["paths"]
            if "passkey" in path
            or path.endswith(
                "/verification/readiness"
            )
        ]

        self.assertEqual(len(paths), 6)

        for path in paths:
            for operation in schema["paths"][path].values():
                self.assertTrue(
                    operation.get("security")
                )


if __name__ == "__main__":
    unittest.main()
