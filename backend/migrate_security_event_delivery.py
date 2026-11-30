from pathlib import Path

from sqlalchemy import text
from database import SessionLocal


def migrate():
    path = (
        Path(__file__).parent
        / "migrations"
        / "security_event_delivery.sql"
    )

    statements = [
        statement.strip()
        for statement in path.read_text().split(";")
        if statement.strip()
        and statement.strip().upper()
        not in {"BEGIN", "COMMIT"}
    ]

    with SessionLocal() as db:
        try:
            for statement in statements:
                db.execute(text(statement))

            db.commit()

        except Exception:
            db.rollback()
            raise

    print("PASS: Security event delivery migration.")


if __name__ == "__main__":
    migrate()
