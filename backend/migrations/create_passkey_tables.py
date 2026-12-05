"""Create persistent WebAuthn credential storage."""

import sys
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1])
)

from sqlalchemy import text
from database import SessionLocal


def migrate():
    with SessionLocal() as db:
        db.execute(text("""
            CREATE TABLE IF NOT EXISTS candidate_passkeys (
                credential_id TEXT PRIMARY KEY,
                user_id VARCHAR(36) NOT NULL
                    REFERENCES users(id)
                    ON DELETE CASCADE,
                public_key BYTEA NOT NULL,
                sign_count BIGINT NOT NULL DEFAULT 0
                    CHECK (sign_count >= 0),
                created_at TIMESTAMPTZ NOT NULL
                    DEFAULT NOW(),
                last_used_at TIMESTAMPTZ
            )
        """))

        db.execute(text("""
            CREATE INDEX IF NOT EXISTS
                idx_candidate_passkeys_user
            ON candidate_passkeys(user_id)
        """))

        db.commit()

    print("PASS: Passkey database migration.")


if __name__ == "__main__":
    migrate()
