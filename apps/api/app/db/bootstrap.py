"""Create the database schema without loading demo data."""

from app.db.models import Base
from app.db.session import SessionLocal, engine


def bootstrap_database() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal.begin():
        pass

    print("Database schema is ready.")


if __name__ == "__main__":
    bootstrap_database()
