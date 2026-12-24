"""Create the database tables if they do not exist yet."""

from app.database import models  # noqa: F401  (registers the tables)
from app.database.connection import Base, engine


def initialize_database() -> None:
    """Create all tables. Existing tables and data are left unchanged."""
    Base.metadata.create_all(bind=engine)


if __name__ == "__main__":
    initialize_database()
    print("Database tables are ready.")
