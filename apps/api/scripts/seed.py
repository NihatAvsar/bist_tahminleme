"""Create the database schema without loading demo data."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def main() -> None:
    from app.db.bootstrap import bootstrap_database

    bootstrap_database()


if __name__ == "__main__":
    main()
