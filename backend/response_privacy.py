def is_sensitive_path(path: str) -> bool:
    return (
        path == "/api"
        or path.startswith("/api/")
        or path == "/jd"
        or path.startswith("/jd/")
        or path == "/interview"
        or path.startswith("/interview/")
    )


class ResponsePrivacyMiddleware:

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):

        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        sensitive = is_sensitive_path(
            scope.get("path", "")
        )

        async def secure_send(message):

            if message["type"] == "http.response.start":
                headers = list(
                    message.get("headers", [])
                )

                replacements = {
                    b"x-content-type-options": b"nosniff",
                    b"referrer-policy": b"no-referrer",
                }

                if sensitive:
                    replacements.update({
                        b"cache-control": b"no-store",
                        b"pragma": b"no-cache",
                        b"expires": b"0",
                    })

                headers = [
                    (key, value)
                    for key, value in headers
                    if key.lower() not in replacements
                ]

                headers.extend(replacements.items())

                message = {
                    **message,
                    "headers": headers,
                }

            await send(message)

        await self.app(
            scope,
            receive,
            secure_send,
        )
