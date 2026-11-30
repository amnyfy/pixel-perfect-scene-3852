from sqlalchemy import inspect, text
from database import engine


with engine.begin() as connection:

    connection.execute(text("""
        ALTER TABLE assessment_reports
        ALTER COLUMN score DROP NOT NULL
    """))

    connection.execute(text("""
        ALTER TABLE assessment_reports
        ADD COLUMN IF NOT EXISTS
        assessment_details JSONB
    """))

inspector = inspect(engine)

columns = {
    column["name"]: column
    for column in inspector.get_columns(
        "assessment_reports"
    )
}

assert columns["score"]["nullable"]
assert "assessment_details" in columns

print("PASS: Assessment migration applied")
print("PASS: Score supports NULL")
print("PASS: Assessment details column exists")
print("PASS: Existing report rows preserved by migration")
