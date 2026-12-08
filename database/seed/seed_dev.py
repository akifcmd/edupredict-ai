"""CLI entrypoint for seeding development synthetic demo data."""
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database.session import SessionLocal
from app.services.seed_service import seed_development_data


if __name__ == "__main__":
    db = SessionLocal()
    try:
        res = seed_development_data(db)
        print("Seed result:", res)
    finally:
        db.close()
