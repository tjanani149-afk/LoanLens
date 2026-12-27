"""Apply any new SQL files in migrations/. Safe to run repeatedly."""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT))

from app.db import connect  # noqa: E402


def migrate(url):
    db = connect(url)
    try:
        db.execute("CREATE TABLE IF NOT EXISTS schema_migrations (name TEXT PRIMARY KEY)")
        applied = {r["name"] for r in db.execute("SELECT name FROM schema_migrations").fetchall()}
        for path in sorted((ROOT / "migrations").glob("*.sql")):
            if path.name in applied:
                continue
            with db.transaction():
                db.execute(path.read_text(encoding="utf-8"))
                db.execute("INSERT INTO schema_migrations (name) VALUES (%s)", (path.name,))
            print(f"Applied {path.name}")
        print("Database is up to date.")
    finally:
        db.close()


if __name__ == "__main__":
    load_dotenv()
    migrate(os.environ["DATABASE_URL"])
