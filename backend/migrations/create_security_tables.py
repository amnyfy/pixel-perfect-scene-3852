import re

from sqlalchemy import text
from database import SessionLocal


with SessionLocal() as db:
    database = db.execute(
        text("SELECT current_database()")
    ).scalar_one()

    if database != "interview_ai":
        raise RuntimeError("Unexpected database.")

    id_type = db.execute(
        text("""
            SELECT format_type(a.atttypid, a.atttypmod)
            FROM pg_attribute a
            WHERE a.attrelid = 'interviews'::regclass
              AND a.attname = 'id'
              AND NOT a.attisdropped
        """)
    ).scalar_one()

    if not re.fullmatch(
        r"uuid|text|character varying(?:\(\d+\))?",
        id_type,
    ):
        raise RuntimeError("Unsupported interview ID type.")

    db.execute(text(f"""
        CREATE TABLE IF NOT EXISTS interview_security_state (
            interview_id {id_type} PRIMARY KEY
                REFERENCES interviews(id) ON DELETE CASCADE,

            fullscreen BOOLEAN NOT NULL,
            visible BOOLEAN NOT NULL,
            focused BOOLEAN NOT NULL,
            camera_ready BOOLEAN NOT NULL,

            last_heartbeat TIMESTAMPTZ NOT NULL
                DEFAULT NOW()
        )
    """))

    db.execute(text(f"""
        CREATE TABLE IF NOT EXISTS interview_security_events (
            id BIGSERIAL PRIMARY KEY,

            interview_id {id_type} NOT NULL
                REFERENCES interviews(id) ON DELETE CASCADE,

            event_type VARCHAR(40) NOT NULL,

            created_at TIMESTAMPTZ NOT NULL
                DEFAULT NOW()
        )
    """))

    db.execute(text("""
        CREATE INDEX IF NOT EXISTS
        idx_security_events_interview
        ON interview_security_events (
            interview_id, created_at
        )
    """))

    db.commit()

    print("PASS: Interview ID type:", id_type)
    print("PASS: Security state table ready.")
    print("PASS: Security event table ready.")
