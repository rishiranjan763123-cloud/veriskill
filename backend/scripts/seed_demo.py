"""Seed demo data. Usage: python scripts/seed_demo.py [--create-tables] [--students 60]"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.db.base import Base, import_all_models  # noqa: E402
from app.db.seed import run_all  # noqa: E402
from app.db.session import SessionLocal, engine  # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--create-tables", action="store_true", help="create tables directly (SQLite/dev only; use Alembic otherwise)")
    ap.add_argument("--students", type=int, default=60)
    args = ap.parse_args()
    if args.create_tables:
        import_all_models()
        Base.metadata.create_all(engine)
    with SessionLocal() as db:
        print(run_all(db, args.students))
    print("Demo logins (password Demo@12345): officer@meridian.edu, rahul.kumar@meridian.edu, recruiter@northstar.com, admin@university.edu")
