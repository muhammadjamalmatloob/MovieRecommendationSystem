"""One-shot backfill: stamp existing reviews with random 1-2 year FUTURE timestamps.

WHY: All reviews inserted before Phase 2.1 had ``created_at: None`` on the Mongo
document, which caused the frontend to display "Just now" / today's date for
every review. The fix going forward (Phase 2.1) sets the real ``datetime.now()``
on insert. This script repairs the historical data so the relative-time
formatter can exercise its full range on every review.

Per project owner instruction: timestamps are randomised 1 to 2 years INTO THE
FUTURE so that the existing corpus looks "recent" in class-project demos.

Run from Backend/ directory:
    python -m scripts.mongo_backfill_created_at --dry-run    # preview
    python -m scripts.mongo_backfill_created_at             # commit

Add ``--limit N`` to backfill only the first N documents (useful for testing).
"""
import argparse
import os
import random
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient

# --- path bootstrap (mirrors scripts/check_schema.py) -------------------------
script_dir = Path(__file__).resolve().parent
base_dir = script_dir.parent if (script_dir.parent / ".env").exists() else script_dir
load_dotenv(dotenv_path=base_dir / ".env")
project_root = os.getenv("PROJECT_ROOT")
if project_root and project_root not in sys.path:
    sys.path.insert(0, project_root)

# --- config --------------------------------------------------------------------
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
MONGO_DB = os.getenv("MONGO_DB_NAME", "movie_db")
COLL_NAME = os.getenv("MONGO_REVIEWS_COLLECTION", "reviews")

# Bounds for the random future timestamp, in days from "now".
DAYS_MIN = 365   # 1 year ahead
DAYS_MAX = 730   # 2 years ahead


def _pick_future_timestamp() -> datetime:
    days = random.randint(DAYS_MIN, DAYS_MAX)
    # Anchor to today's UTC midnight + a random intra-day offset so timestamps
    # don't all share the exact same minute.
    base = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    return base + timedelta(days=days, seconds=random.randint(0, 86_399))


def collect_missing(coll, limit=None):
    """Yield (doc_id, review_id) for every review whose created_at is null/missing."""
    cursor = coll.find(
        {"$or": [{"created_at": None}, {"created_at": {"$exists": False}}]},
        projection={"review_id": 1, "_id": 1}
    )
    if limit:
        cursor = cursor.limit(limit)
    return [(doc["_id"], doc.get("review_id")) for doc in cursor]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run", action="store_true", help="Preview changes without writing.")
    ap.add_argument("--limit", type=int, default=None, help="Cap the number of docs updated.")
    ap.add_argument("--seed", type=int, default=None, help="Seed the random generator for reproducible runs.")
    args = ap.parse_args()

    if args.seed is not None:
        random.seed(args.seed)

    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=2000)
    coll = client[MONGO_DB][COLL_NAME]

    targets = collect_missing(coll, limit=args.limit)
    if not targets:
        print("[mongo_backfill_created_at] No reviews with null/missing created_at. Nothing to do.")
        return

    print(f"[mongo_backfill_created_at] Found {len(targets)} review(s) needing a timestamp.")
    for _id, rid in targets[:5]:
        ts = _pick_future_timestamp()
        print(f"  review_id={rid} _id={_id} -> {ts.isoformat()}")
    if len(targets) > 5:
        print(f"  ... and {len(targets) - 5} more")

    if args.dry_run:
        print("[mongo_backfill_created_at] --dry-run set; no writes performed.")
        return

    updated = 0
    for _id, _rid in targets:
        ts = _pick_future_timestamp()
        result = coll.update_one({"_id": _id}, {"$set": {"created_at": ts}})
        if result.modified_count == 1:
            updated += 1
    print(f"[mongo_backfill_created_at] Updated {updated} review(s) with random future timestamps.")


if __name__ == "__main__":
    sys.exit(main())
