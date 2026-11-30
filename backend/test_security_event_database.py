import unittest
from uuid import uuid4

from sqlalchemy import text

from database import SessionLocal


class SecurityEventDatabaseTests(unittest.TestCase):

    def test_persistent_deduplication(self):

        with SessionLocal() as db:

            try:
                interview_id = db.execute(
                    text("""
                        SELECT id
                        FROM interviews
                        LIMIT 1
                    """)
                ).scalar()

                self.assertIsNotNone(interview_id)

                event_id = str(uuid4())

                statement = text("""
                    INSERT INTO interview_security_events (
                        interview_id,
                        event_type,
                        client_event_id
                    )
                    VALUES (
                        :interview_id,
                        'browser_tab_hidden',
                        CAST(:event_id AS UUID)
                    )
                    ON CONFLICT (
                        interview_id,
                        client_event_id
                    )
                    WHERE client_event_id IS NOT NULL
                    DO NOTHING
                """)

                params = {
                    "interview_id": str(interview_id),
                    "event_id": event_id,
                }

                first = db.execute(statement, params)
                second = db.execute(statement, params)

                self.assertEqual(first.rowcount, 1)
                self.assertEqual(second.rowcount, 0)

                count = db.execute(
                    text("""
                        SELECT COUNT(*)
                        FROM interview_security_events
                        WHERE client_event_id =
                            CAST(:event_id AS UUID)
                    """),
                    {"event_id": event_id},
                ).scalar()

                self.assertEqual(count, 1)

            finally:
                db.rollback()


if __name__ == "__main__":
    unittest.main()
