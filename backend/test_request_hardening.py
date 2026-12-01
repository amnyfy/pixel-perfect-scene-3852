import asyncio
import unittest

from unittest.mock import patch

from request_limits import (
    RequestSizeMiddleware,
    BodyAdmission,
    get_body_limit,
    DEFAULT_LIMIT,
    JD_UPLOAD_LIMIT,
    AUDIO_UPLOAD_LIMIT,
)


async def application(scope, receive, send):
    message = await receive()

    await send({
        "type": "http.response.start",
        "status": 200,
        "headers": [],
    })

    await send({
        "type": "http.response.body",
        "body": message.get("body", b""),
    })


async def invoke(
    middleware,
    headers=None,
    messages=None,
    delay=0,
):
    sent = []

    scope = {
        "type": "http",
        "method": "POST",
        "path": "/example",
        "headers": headers or [],
    }

    queue = list(
        messages if messages is not None
        else [{
            "type": "http.request",
            "body": b"hello",
            "more_body": False,
        }]
    )

    async def receive():
        if delay:
            await asyncio.sleep(delay)

        if queue:
            return queue.pop(0)

        return {"type": "http.disconnect"}

    async def send(message):
        sent.append(message)

    await middleware(scope, receive, send)

    return sent


class RequestHardeningTests(
    unittest.IsolatedAsyncioTestCase
):

    def setUp(self):
        self.middleware = RequestSizeMiddleware(
            application
        )

    async def test_valid_request(self):
        result = await invoke(self.middleware)

        self.assertEqual(result[0]["status"], 200)
        self.assertEqual(result[1]["body"], b"hello")

    async def test_valid_content_length(self):
        result = await invoke(
            self.middleware,
            headers=[(b"content-length", b"5")],
        )

        self.assertEqual(result[0]["status"], 200)

    async def test_duplicate_content_length(self):
        result = await invoke(
            self.middleware,
            headers=[
                (b"content-length", b"5"),
                (b"content-length", b"5"),
            ],
        )

        self.assertEqual(result[0]["status"], 400)

    async def test_invalid_lengths(self):
        for value in (
            b"-1", b"+5", b"abc",
            b" 5", b"5 ", b"",
        ):
            with self.subTest(value=value):
                result = await invoke(
                    self.middleware,
                    headers=[
                        (b"content-length", value)
                    ],
                )

                self.assertEqual(
                    result[0]["status"], 400
                )

    async def test_length_mismatch(self):
        result = await invoke(
            self.middleware,
            headers=[(b"content-length", b"10")],
        )

        self.assertEqual(result[0]["status"], 400)

    async def test_declared_oversize(self):
        result = await invoke(
            self.middleware,
            headers=[(
                b"content-length",
                str(DEFAULT_LIMIT + 1).encode(),
            )],
        )

        self.assertEqual(result[0]["status"], 413)

    async def test_actual_oversize(self):
        result = await invoke(
            self.middleware,
            messages=[{
                "type": "http.request",
                "body": b"x" * (DEFAULT_LIMIT + 1),
                "more_body": False,
            }],
        )

        self.assertEqual(result[0]["status"], 413)

    async def test_chunked_request(self):
        result = await invoke(
            self.middleware,
            messages=[
                {
                    "type": "http.request",
                    "body": b"hello ",
                    "more_body": True,
                },
                {
                    "type": "http.request",
                    "body": b"world",
                    "more_body": False,
                },
            ],
        )

        self.assertEqual(result[0]["status"], 200)
        self.assertEqual(
            result[1]["body"], b"hello world"
        )

    async def test_timeout(self):
        with patch(
            "request_limits.BODY_READ_TIMEOUT",
            0.01,
        ):
            result = await invoke(
                self.middleware,
                delay=0.05,
            )

        self.assertEqual(result[0]["status"], 408)
        self.assertEqual(
            self.middleware.admission.active, 0
        )

    async def test_admission_limit(self):
        self.middleware.admission = BodyAdmission(1)

        self.assertTrue(
            self.middleware.admission.acquire()
        )

        try:
            result = await invoke(self.middleware)

            self.assertEqual(
                result[0]["status"], 503
            )

            self.assertIn(
                (b"retry-after", b"3"),
                result[0]["headers"],
            )
        finally:
            self.middleware.admission.release()

        result = await invoke(self.middleware)

        self.assertEqual(result[0]["status"], 200)

    async def test_disconnect_releases_slot(self):
        await invoke(
            self.middleware,
            messages=[{
                "type": "http.disconnect",
            }],
        )

        self.assertEqual(
            self.middleware.admission.active, 0
        )

    async def test_exception_releases_slot(self):

        async def failing_app(
            scope, receive, send
        ):
            raise RuntimeError("Synthetic failure")

        middleware = RequestSizeMiddleware(
            failing_app
        )

        with self.assertRaises(RuntimeError):
            await invoke(middleware)

        self.assertEqual(
            middleware.admission.active, 0
        )

    async def test_route_limits_preserved(self):
        self.assertEqual(
            get_body_limit("/jd/extract"),
            JD_UPLOAD_LIMIT,
        )

        self.assertEqual(
            get_body_limit(
                "/api/interviews/example/transcribe"
            ),
            AUDIO_UPLOAD_LIMIT,
        )

        self.assertEqual(
            get_body_limit("/api/auth/login"),
            DEFAULT_LIMIT,
        )


if __name__ == "__main__":
    unittest.main()
