"""Create account-linked enrollment consent tables."""

import sys
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1])
)

from sqlalchemy import text
from database import engine


def migrate():
    with engine.begin() as connection:
        connection.execute(text("""
            CREATE TABLE IF NOT EXISTS
            candidate_enrollments (
                user_id VARCHAR(36) PRIMARY KEY
                    REFERENCES users(id)
                    ON DELETE CASCADE,

                policy_version VARCHAR(80) NOT NULL,

                consent_at TIMESTAMPTZ NOT NULL
                    DEFAULT NOW(),

                withdrawn_at TIMESTAMPTZ,

                updated_at TIMESTAMPTZ NOT NULL
                    DEFAULT NOW()
            )
        """))

    print("PASS: Candidate enrollment table available.")


if __name__ == "__main__":
    migrate()
