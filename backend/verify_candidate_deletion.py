from uuid import uuid4
from datetime import datetime, timezone

from sqlalchemy import text

from database import SessionLocal


user_id = str(uuid4())
interview_id = str(uuid4())
message_id = str(uuid4())

now = datetime.now(timezone.utc)

tables = [
    "assessment_reports",
    "interview_messages",
    "interview_security_events",
    "interview_security_state",
    "interviews",
    "candidate_verifications",
    "users",
]


with SessionLocal() as db:

    try:
        before = {
            table: db.execute(
                text(f"SELECT COUNT(*) FROM {table}")
            ).scalar_one()
            for table in tables
        }

        db.execute(text("""
            INSERT INTO users
                (id, name, email, password_hash)
            VALUES
                (:id, 'Synthetic Privacy Test',
                 :email, 'disabled-test-account')
        """), {
            "id": user_id,
            "email": f"{user_id}@example.invalid",
        })

        db.execute(text("""
            INSERT INTO interviews
                (id, user_id, role, type, difficulty,
                 duration, scheduled_at, status,
                 questions_answered)
            VALUES
                (:id, :user_id, 'Synthetic Test',
                 'Technical', 'Beginner',
                 15, :now, 'scheduled', 0)
        """), {
            "id": interview_id,
            "user_id": user_id,
            "now": now,
        })

        db.execute(text("""
            INSERT INTO interview_messages
                (id, interview_id, speaker,
                 text, sequence_number)
            VALUES
                (:id, :interview_id,
                 'interviewer', 'Synthetic question', 1)
        """), {
            "id": message_id,
            "interview_id": interview_id,
        })

        db.execute(text("""
            INSERT INTO assessment_reports
                (interview_id, score, strengths,
                 improvements, not_assessed)
            VALUES
                (:id, NULL, '[]'::jsonb,
                 '[]'::jsonb, '[]'::jsonb)
        """), {"id": interview_id})

        db.execute(text("""
            INSERT INTO interview_security_state
                (interview_id, fullscreen, visible,
                 focused, camera_ready, last_heartbeat)
            VALUES
                (:id, TRUE, TRUE, TRUE, TRUE, NOW())
        """), {"id": interview_id})

        db.execute(text("""
            INSERT INTO interview_security_events
                (interview_id, event_type)
            VALUES
                (:id, 'tab_hidden')
        """), {"id": interview_id})

        db.execute(text("""
            INSERT INTO candidate_verifications
                (user_id, declared_name, status,
                 consent_at, requested_at)
            VALUES
                (:id, 'Synthetic Candidate',
                 'pending', NOW(), NOW())
        """), {"id": user_id})

        print("PASS: Synthetic privacy fixture created")

        for table in tables:
            count = db.execute(
                text(f"SELECT COUNT(*) FROM {table}")
            ).scalar_one()

            assert count == before[table] + 1, table

        print("PASS: All seven fixture records verified")

        result = db.execute(
            text("DELETE FROM users WHERE id = :id"),
            {"id": user_id},
        )

        assert result.rowcount == 1

        for table in tables:
            count = db.execute(
                text(f"SELECT COUNT(*) FROM {table}")
            ).scalar_one()

            assert count == before[table], table

            print(
                f"PASS: {table} cascade verified"
            )

        print("PASS: Existing record counts preserved")

    finally:
        db.rollback()

        print("PASS: Test transaction rolled back")


print("CANDIDATE DELETION TEST PASSED")
