import math
import re
import time

from collections import deque
from threading import Lock

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse


WINDOW_SECONDS = 60
MAX_BUCKETS = 10000

RULES = {
    "register": 5,
    "login": 10,
    "extract": 10,
    "analyze": 10,
    "question": 20,
    "report": 5,
    "transcribe": 15,
    "speech": 30,
    "passive_camera": 60,
    "passkey_register": 5,
    "passkey_authenticate": 15,

    "general": 120,
}


def get_operation(method, path):

    if method.upper() == "POST":
        normalized = path.rstrip("/")

        if normalized in (
            "/api/passkeys/register/options",
            "/api/passkeys/register/verify",
        ):
            return "passkey_register"

        if (
            normalized.startswith("/api/interviews/")
            and normalized.endswith((
                "/passkey/options",
                "/passkey/verify",
            ))
        ):
            return "passkey_authenticate"

    path = path.rstrip("/")

    if method == "POST":
        if re.fullmatch(
            r"/api/interviews/[^/]+/verification/passive/observe",
            path,
        ):
            return "passive_camera"

        exact_routes = {
            "/api/auth/register": "register",
            "/api/auth/login": "login",
            "/jd/extract": "extract",
            "/jd/analyze": "analyze",
            "/interview/question": "question",
            "/interview/report": "report",
        }

        if path in exact_routes:
            return exact_routes[path]

        if re.fullmatch(
            r"/api/interviews/[^/]+/transcribe", path
        ):
            return "transcribe"

        if re.fullmatch(
            r"/api/interviews/[^/]+/(start|answer)", path
        ):
            return "question"

        if re.fullmatch(
            r"/api/interviews/[^/]+/complete", path
        ):
            return "report"

    if method == "PUT" and re.fullmatch(
        r"/api/interviews/[^/]+/prepare", path
    ):
        return "analyze"

    if method == "GET" and re.fullmatch(
        r"/api/interviews/[^/]+/questions/[^/]+/audio",
        path,
    ):
        return "speech"

    return "general"


class RateLimiter:

    def __init__(self):
        self.buckets = {}
        self.lock = Lock()
        self.last_cleanup = time.monotonic()

    def cleanup(self, now):
        expired = []

        for key, bucket in self.buckets.items():
            while bucket and now - bucket[0] >= WINDOW_SECONDS:
                bucket.popleft()

            if not bucket:
                expired.append(key)

        for key in expired:
            del self.buckets[key]

        self.last_cleanup = now

    def allow(self, client_ip, operation):
        now = time.monotonic()
        key = (client_ip, operation)
        limit = RULES[operation]

        with self.lock:
            if (
                now - self.last_cleanup >= WINDOW_SECONDS
                or len(self.buckets) >= MAX_BUCKETS
            ):
                self.cleanup(now)

            if (
                key not in self.buckets
                and len(self.buckets) >= MAX_BUCKETS
            ):
                return False, 60

            bucket = self.buckets.setdefault(key, deque())

            while bucket and now - bucket[0] >= WINDOW_SECONDS:
                bucket.popleft()

            if len(bucket) >= limit:
                retry_after = max(
                    1,
                    math.ceil(
                        WINDOW_SECONDS - (now - bucket[0])
                    ),
                )

                return False, retry_after

            bucket.append(now)

            return True, 0


limiter = RateLimiter()


class RateLimitMiddleware(BaseHTTPMiddleware):

    async def dispatch(self, request, call_next):

        path = request.url.path

        if (
            request.method == "OPTIONS"
            or path.rstrip("/") == "/health"
        ):
            return await call_next(request)

        client_ip = (
            request.client.host
            if request.client
            else "unknown"
        )

        operation = get_operation(
            request.method,
            path,
        )

        allowed, retry_after = limiter.allow(
            client_ip,
            operation,
        )

        if not allowed:
            return JSONResponse(
                status_code=429,
                content={
                    "detail": (
                        "Too many requests. "
                        "Please wait before trying again."
                    )
                },
                headers={
                    "Retry-After": str(retry_after),
                    "Cache-Control": "no-store",
                },
            )

        return await call_next(request)
