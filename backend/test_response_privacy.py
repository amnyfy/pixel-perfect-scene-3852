import unittest

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from response_privacy import (
    ResponsePrivacyMiddleware,
    is_sensitive_path,
)


class ResponsePrivacyTests(unittest.TestCase):

    def setUp(self):
        app = FastAPI()

        @app.get("/api/auth/me")
        def account():
            return {"synthetic": True}

        @app.get("/api/interviews")
        def interviews():
            return []

        @app.get("/api/protected")
        def protected():
            raise HTTPException(401, "Unauthorized")

        @app.get("/health")
        def health():
            return {"status": "ok"}

        @app.get("/api/cache-test")
        def cache_test():
            from starlette.responses import JSONResponse

            return JSONResponse(
                {"synthetic": True},
                headers={
                    "Cache-Control": "public, max-age=3600"
                },
            )

        app.add_middleware(
            ResponsePrivacyMiddleware
        )

        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_sensitive_paths(self):
        for path in (
            "/api/auth/login",
            "/api/auth/me",
            "/api/interviews",
            "/api/interviews/example/report",
            "/jd/extract",
            "/interview/question",
            "/interview/report",
        ):
            with self.subTest(path=path):
                self.assertTrue(
                    is_sensitive_path(path)
                )

    def test_public_paths(self):
        for path in (
            "/health",
            "/docs",
            "/openapi.json",
            "/api-example",
        ):
            with self.subTest(path=path):
                self.assertFalse(
                    is_sensitive_path(path)
                )

    def test_account_not_cached(self):
        response = self.client.get("/api/auth/me")

        self.assertEqual(
            response.headers["cache-control"],
            "no-store",
        )

    def test_interviews_not_cached(self):
        response = self.client.get("/api/interviews")

        self.assertEqual(
            response.headers["cache-control"],
            "no-store",
        )

    def test_authentication_errors_not_cached(self):
        response = self.client.get("/api/protected")

        self.assertEqual(response.status_code, 401)

        self.assertEqual(
            response.headers["cache-control"],
            "no-store",
        )

    def test_existing_cache_header_replaced(self):
        response = self.client.get("/api/cache-test")

        self.assertEqual(
            response.headers.get_list("cache-control"),
            ["no-store"],
        )

    def test_content_type_protection(self):
        response = self.client.get("/api/auth/me")

        self.assertEqual(
            response.headers["x-content-type-options"],
            "nosniff",
        )

    def test_referrer_protection(self):
        response = self.client.get("/api/auth/me")

        self.assertEqual(
            response.headers["referrer-policy"],
            "no-referrer",
        )

    def test_legacy_cache_headers(self):
        response = self.client.get("/api/auth/me")

        self.assertEqual(
            response.headers["pragma"],
            "no-cache",
        )

        self.assertEqual(
            response.headers["expires"],
            "0",
        )

    def test_health_unaffected(self):
        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json(),
            {"status": "ok"},
        )

        self.assertNotIn(
            "cache-control",
            response.headers,
        )


if __name__ == "__main__":
    unittest.main()
