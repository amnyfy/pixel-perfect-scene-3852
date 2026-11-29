import os

from urllib.parse import urlsplit
from dotenv import load_dotenv

load_dotenv()

DEFAULT_ORIGINS = (
    "http://localhost:8080,"
    "http://127.0.0.1:8080"
)


def get_allowed_origins():
    raw = os.getenv(
        "ALLOWED_ORIGINS",
        DEFAULT_ORIGINS,
    )

    origins = list(dict.fromkeys(
        value.strip()
        for value in raw.split(",")
        if value.strip()
    ))

    if not origins:
        raise RuntimeError(
            "At least one allowed origin is required."
        )

    for origin in origins:
        parsed = urlsplit(origin)

        if (
            "*" in origin
            or parsed.scheme not in {"http", "https"}
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.path
            or parsed.query
            or parsed.fragment
        ):
            raise RuntimeError(
                f"Invalid CORS origin: {origin}"
            )

    return origins


ALLOWED_ORIGINS = get_allowed_origins()
