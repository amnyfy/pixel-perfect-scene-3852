import os
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

import database

SECRET_KEY = os.environ["JWT_SECRET"]
ALGORITHM = "HS256"
EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "60"))

if len(SECRET_KEY) < 32:
    raise RuntimeError("JWT secret is too short.")

password_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    return password_hasher.verify(password, hashed)


def create_access_token(user_id: str) -> str:
    now = datetime.now(timezone.utc)

    payload = {
        "sub": user_id,
        "iat": now,
        "exp": now + timedelta(minutes=EXPIRE_MINUTES),
        "iss": "interview-ai",
        "aud": "interview-ai-api"
    }

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


MAX_TOKEN_LENGTH = 4096


def decode_access_token(token: str) -> str:
    if (
        not isinstance(token, str)
        or not token
        or len(token) > MAX_TOKEN_LENGTH
        or not token.isascii()
        or token.count(".") != 2
    ):
        raise jwt.InvalidTokenError(
            "Invalid token format."
        )

    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            issuer="interview-ai",
            audience="interview-ai-api",
            options={
                "require": [
                    "sub", "iat", "exp",
                    "iss", "aud"
                ],
                "strict_aud": True,
            },
        )
    except (TypeError, ValueError, OverflowError) as exc:
        raise jwt.InvalidTokenError(
            "Invalid token claims."
        ) from exc

    subject = payload["sub"]

    if (
        not isinstance(subject, str)
        or not subject
        or len(subject) > 36
        or subject != subject.strip()
        or not subject.isascii()
        or not all(
            char.isalnum() or char in "-_"
            for char in subject
        )
    ):
        raise jwt.InvalidTokenError(
            "Invalid token subject."
        )

    issued_at = payload["iat"]
    expires_at = payload["exp"]

    if (
        type(issued_at) is not int
        or type(expires_at) is not int
        or issued_at < 0
        or expires_at <= issued_at
    ):
        raise jwt.InvalidTokenError(
            "Invalid token timestamps."
        )

    if "nbf" in payload:
        if type(payload["nbf"]) is not int:
            raise jwt.InvalidTokenError(
                "Invalid activation timestamp."
            )

    return subject
