import asyncio
import re

from threading import Lock
from starlette.responses import JSONResponse


MIB = 1024 * 1024

DEFAULT_LIMIT = 1 * MIB
PASSIVE_IMAGE_BODY_LIMIT = MIB + 64 * 1024
JD_UPLOAD_LIMIT = 6 * MIB
AUDIO_UPLOAD_LIMIT = 11 * MIB

BODY_READ_TIMEOUT = 30
MAX_CONCURRENT_BODY_READERS = 8


def get_body_limit(path):
    path = path.rstrip("/")

    if re.fullmatch(
        r"/api/interviews/[^/]+/verification/passive/observe",
        path,
    ):
        return PASSIVE_IMAGE_BODY_LIMIT

    if path == "/jd/extract":
        return JD_UPLOAD_LIMIT

    if re.fullmatch(
        r"/api/interviews/[^/]+/transcribe",
        path,
    ):
        return AUDIO_UPLOAD_LIMIT

    return DEFAULT_LIMIT


class BodyAdmission:

    def __init__(self, limit):
        self.limit = limit
        self.active = 0
        self.lock = Lock()

    def acquire(self):
        with self.lock:
            if self.active >= self.limit:
                return False

            self.active += 1
            return True

    def release(self):
        with self.lock:
            self.active -= 1


class RequestSizeMiddleware:

    def __init__(self, app):
        self.app = app
        self.admission = BodyAdmission(
            MAX_CONCURRENT_BODY_READERS
        )

    async def __call__(self, scope, receive, send):

        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        limit = get_body_limit(scope["path"])

        async def reject(status, detail, headers=None):
            response = JSONResponse(
                status_code=status,
                content={"detail": detail},
                headers={
                    "Cache-Control": "no-store",
                    **(headers or {}),
                },
            )
            await response(scope, receive, send)

        headers = scope.get("headers", [])

        lengths = [
            value for key, value in headers
            if key.lower() == b"content-length"
        ]

        declared_length = None

        if len(lengths) > 1:
            await reject(
                400, "Invalid Content-Length."
            )
            return

        if lengths:
            raw_length = lengths[0]

            if (
                len(raw_length) > 20
                or not re.fullmatch(
                    rb"[0-9]+", raw_length
                )
            ):
                await reject(
                    400, "Invalid Content-Length."
                )
                return

            declared_length = int(raw_length)

            if declared_length > limit:
                await reject(
                    413, "Request body is too large."
                )
                return

        if not self.admission.acquire():
            await reject(
                503,
                "Server is busy. Please retry.",
                {"Retry-After": "3"},
            )
            return

        try:
            chunks = []
            total = 0

            try:
                async with asyncio.timeout(
                    BODY_READ_TIMEOUT
                ):
                    while True:
                        message = await receive()

                        if (
                            message["type"]
                            == "http.disconnect"
                        ):
                            return

                        body = message.get(
                            "body", b""
                        )

                        total += len(body)

                        if total > limit:
                            await reject(
                                413,
                                "Request body is too large.",
                            )
                            return

                        if body:
                            chunks.append(body)

                        if not message.get(
                            "more_body", False
                        ):
                            break

            except TimeoutError:
                await reject(
                    408,
                    "Request body timed out.",
                )
                return

            if (
                declared_length is not None
                and declared_length != total
            ):
                await reject(
                    400,
                    "Content-Length mismatch.",
                )
                return

            body = b"".join(chunks)
            chunks.clear()

            delivered = False

            async def replay_receive():
                nonlocal delivered

                if not delivered:
                    delivered = True

                    return {
                        "type": "http.request",
                        "body": body,
                        "more_body": False,
                    }

                return await receive()

            await self.app(
                scope, replay_receive, send
            )

        finally:
            self.admission.release()
