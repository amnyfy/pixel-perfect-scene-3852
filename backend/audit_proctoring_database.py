from sqlalchemy import text
from database import SessionLocal

tables = [
    "interviews",
    "assessment_reports",
    "interview_security_state",
    "interview_security_events",
]

with SessionLocal() as db:
    db.execute(text("SET TRANSACTION READ ONLY"))

    print("===== TABLE INVENTORY =====")

    for table in tables:
        exists = db.execute(
            text("SELECT to_regclass(:name)"),
            {"name": table},
        ).scalar()

        print(table, ":", exists)

        assert exists is not None, (
            f"Missing table: {table}"
        )

    print("\n===== SECURITY TABLE COLUMNS =====")

    rows = db.execute(text("""
        SELECT table_name, column_name,
               data_type, is_nullable
        FROM information_schema.columns
        WHERE table_name IN (
            'interview_security_state',
            'interview_security_events'
        )
        ORDER BY table_name, ordinal_position
    """)).mappings()

    for row in rows:
        print(dict(row))

    print("\n===== SECURITY CONSTRAINTS =====")

    rows = db.execute(text("""
        SELECT table_name, constraint_name,
               constraint_type
        FROM information_schema.table_constraints
        WHERE table_name IN (
            'interview_security_state',
            'interview_security_events'
        )
        ORDER BY table_name, constraint_name
    """)).mappings()

    for row in rows:
        print(dict(row))

    print("\n===== SECURITY INDEXES =====")

    rows = db.execute(text("""
        SELECT tablename, indexname, indexdef
        FROM pg_indexes
        WHERE tablename IN (
            'interview_security_state',
            'interview_security_events'
        )
    """)).mappings()

    for row in rows:
        print(dict(row))

    print("\n===== RECORD COUNTS =====")

    for table in tables:
        count = db.execute(
            text(f"SELECT COUNT(*) FROM {table}")
        ).scalar()

        print(table, ":", count)

    print("\n===== ORPHAN RECORD CHECK =====")

    for table in [
        "interview_security_state",
        "interview_security_events",
    ]:
        count = db.execute(text(f"""
            SELECT COUNT(*)
            FROM {table} s
            LEFT JOIN interviews i
                ON i.id = s.interview_id
            WHERE i.id IS NULL
        """)).scalar()

        print(table, "orphan records:", count)

        assert count == 0

    print("\n===== SECURITY EVENT DISTRIBUTION =====")

    rows = db.execute(text("""
        SELECT event_type, COUNT(*) AS count
        FROM interview_security_events
        GROUP BY event_type
        ORDER BY event_type
    """)).mappings()

    for row in rows:
        print(dict(row))

    print("\n===== ASSESSMENT PERSISTENCE =====")

    row = db.execute(text("""
        SELECT COUNT(*) AS total_reports,
            COUNT(*) FILTER (
                WHERE assessment_details IS NOT NULL
            ) AS detailed_reports,
            COUNT(*) FILTER (
                WHERE assessment_details IS NULL
            ) AS legacy_reports
        FROM assessment_reports
    """)).mappings().one()

    print(dict(row))

    db.rollback()

print("\nPASS: Read-only database audit completed.")
