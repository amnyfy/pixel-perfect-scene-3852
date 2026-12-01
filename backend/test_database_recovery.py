import unittest

from unittest.mock import MagicMock, patch

from sqlalchemy import text

from database import get_db, SessionLocal


class DatabaseLifecycleTests(unittest.TestCase):

    def test_normal_session_cleanup(self):
        session = MagicMock()

        with patch(
            "database.SessionLocal",
            return_value=session,
        ):
            dependency = get_db()

            self.assertIs(next(dependency), session)

            with self.assertRaises(StopIteration):
                next(dependency)

            session.close.assert_called_once()
            session.rollback.assert_not_called()

    def test_failed_session_rollback(self):
        session = MagicMock()

        with patch(
            "database.SessionLocal",
            return_value=session,
        ):
            dependency = get_db()
            next(dependency)

            with self.assertRaises(RuntimeError):
                dependency.throw(
                    RuntimeError("Synthetic failure")
                )

            session.rollback.assert_called_once()
            session.close.assert_called_once()

    def test_connection_released_on_close(self):
        session = MagicMock()

        with patch(
            "database.SessionLocal",
            return_value=session,
        ):
            dependency = get_db()
            next(dependency)
            dependency.close()

            session.close.assert_called_once()

    def test_original_exception_preserved(self):
        session = MagicMock()
        error = ValueError("Synthetic error")

        with patch(
            "database.SessionLocal",
            return_value=session,
        ):
            dependency = get_db()
            next(dependency)

            with self.assertRaises(ValueError) as result:
                dependency.throw(error)

            self.assertIs(result.exception, error)


class DatabaseIntegrationTests(unittest.TestCase):

    def test_database_connection(self):
        with SessionLocal() as db:
            result = db.execute(
                text("SELECT 1")
            ).scalar_one()

            self.assertEqual(result, 1)

    def test_recovery_after_sql_error(self):
        with SessionLocal() as db:
            try:
                with self.assertRaises(Exception):
                    db.execute(text("SELECT 1 / 0"))

                db.rollback()

                result = db.execute(
                    text("SELECT 1")
                ).scalar_one()

                self.assertEqual(result, 1)

            finally:
                db.rollback()

    def test_independent_sessions(self):
        with SessionLocal() as first:
            with SessionLocal() as second:

                self.assertIsNot(first, second)

                first.execute(text("SELECT 1"))
                second.execute(text("SELECT 1"))

                first.rollback()

                result = second.execute(
                    text("SELECT 1")
                ).scalar_one()

                self.assertEqual(result, 1)


if __name__ == "__main__":
    unittest.main()
