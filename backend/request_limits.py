import re

from starlette.responses import JSONResponse


MIB = 1024 * 1024

DEFAULT_LIMIT = 1 * MIB
JD_UPLOAD_LIMIT = 6 * MIB
AUDIO_UPLOAD_LIMIT = 11 * MIB


def get_body_limit(path):
    path = path.rstrip("/")

    if path == "/jd/extract":
        return JD_UPLOAD_LIMIT

    if re.fullmatch(
        r"/api/interviews/[^/]+/transcribe",
        path,
    ):
        return AUDIO_UPLOAD_LIMIT

    return DEFAULT_LIMIT


class RequestSizeMiddleware:

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):

        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        limit = get_body_limit(scope["path"])

        async def reject(status, detail):
            response = JSONResponse(
                status_code=status,
                content={"detail": detail},
            )
            await response(scope, receive, send)

        headers = scope.get("headers", [])

        lengths = [
            value for key, value in headers
            if key.lower() == b"content-length"
        ]

        if len(lengths) > 1:
            await reject(400, "Invalid Content-Length.")
            return

        if lengths:
            try:
                length = int(lengths[0])

                if length < 0:
                    raise ValueError()

            except ValueError:
                await reject(400, "Invalid Content-Length.")
                return

            if length > limit:
                await reject(413, "Request body is too large.")
                return

        chunks = []
        total = 0

        while True:
            message = await receive()

            if message["type"] == "http.disconnect":
                return

            body = message.get("body", b"")
            total += len(body)

            if total > limit:
                await reject(413, "Request body is too large.")
                return

            if body:
                chunks.append(body)

            if not message.get("more_body", False):
                break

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

        await self.app(scope, replay_receive, send)
