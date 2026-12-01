from sqlalchemy import inspect, text
from database import SessionLocal


with SessionLocal() as db:

    db.execute(text("SET TRANSACTION READ ONLY"))

    connection = db.connection()
    inspector = inspect(connection)

    preparer = connection.dialect.identifier_preparer

    print("===== CANDIDATE DATA INVENTORY =====")

    for table in sorted(
        inspector.get_table_names(schema="public")
    ):
        print(f"\n===== TABLE: {table} =====")

        columns = inspector.get_columns(
            table,
            schema="public",
        )

        for column in columns:
            print(
                "COLUMN:",
                column["name"],
                "| TYPE:",
                column["type"],
                "| NULLABLE:",
                column["nullable"],
            )

        for foreign_key in inspector.get_foreign_keys(
            table,
            schema="public",
        ):
            print(
                "FOREIGN KEY:",
                foreign_key["constrained_columns"],
                "->",
                foreign_key["referred_table"],
                foreign_key["referred_columns"],
                "| OPTIONS:",
                foreign_key.get("options", {}),
            )

        quoted = preparer.quote(table)

        count = db.execute(
            text(
                f'SELECT COUNT(*) FROM public.{quoted}'
            )
        ).scalar_one()

        print("RECORD COUNT:", count)

    db.rollback()

print("\nPASS: Read-only privacy audit completed.")
