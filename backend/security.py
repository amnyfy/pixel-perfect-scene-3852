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


def decode_access_token(token: str) -> str:
    payload = jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM],
        issuer="interview-ai",
        audience="interview-ai-api",
        options={"require": ["sub", "iat", "exp"]}
    )

    return payload["sub"]
