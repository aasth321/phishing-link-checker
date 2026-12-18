
"""Initialize and verify the database schema."""

from sqlalchemy import inspect, text

from app.database.connection import Base, engine
from app.database import models  # noqa: F401


def initialize_database():
    """Create tables and apply the required URL label migration."""

    Base.metadata.create_all(bind=engine)

    inspector = inspect(engine)

    # Add the label column if the database was created
    # before true_label was added to the SQLAlchemy model.
    url_columns = {
        column["name"]
        for column in inspector.get_columns("urls")
    }

    if "true_label" not in url_columns:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "ALTER TABLE urls "
                    "ADD COLUMN true_label INTEGER"
                )
            )
        print("[MIGRATION] Added true_label to URLs table.")

    inspector = inspect(engine)
    tables = inspector.get_table_names()

    required_tables = {
        "urls",
        "verdicts",
        "lists",
        "reports",
        "model_versions",
    }

    missing = required_tables - set(tables)

    if missing:
        raise RuntimeError(
            f"Database initialization incomplete: {missing}"
        )

    print("\nDATABASE READY")
    print("----------------------------")

    for table in sorted(required_tables):
        columns = inspector.get_columns(table)
        print(f"[OK] {table}: {len(columns)} columns")

    print("\nAll five tables verified.")


if __name__ == "__main__":
    initialize_database()
