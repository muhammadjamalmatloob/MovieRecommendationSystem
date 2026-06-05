import os
import sys
from collections import defaultdict
from dotenv import load_dotenv
from pathlib import Path

script_dir = Path(__file__).resolve().parent
base_dir = script_dir.parent
env_path = base_dir / ".env"
sys.path.insert(0, str(base_dir))
load_dotenv(dotenv_path=env_path)

PIPELINE_BATCH = 200


def seed_redis_watchlist():
    from database.pgsql_database import SessionLocal
    from models.pgsql_models import UserWatchlists
    from database.redis_cache import get_redis_client

    print("[redis_watchlist_seed] Loading watchlist rows from PGSQL...")
    db = SessionLocal()
    try:
        rows = db.query(UserWatchlists.user_id, UserWatchlists.movie_id).all()
    finally:
        db.close()
    print(f"[redis_watchlist_seed] Read {len(rows)} watchlist rows from PGSQL.")

    user_watchlists = defaultdict(list)
    for w in rows:
        user_watchlists[w.user_id].append(w.movie_id)
    total_users = len(user_watchlists)
    total_movies = sum(len(v) for v in user_watchlists.values())
    print(f"[redis_watchlist_seed] Aggregated: {total_users} users, {total_movies} movie memberships.")

    r = get_redis_client()
    if r is None:
        print("[redis_watchlist_seed] Redis unavailable. PGSQL is the source of truth — "
              "the app will continue to serve watchlist reads directly from PGSQL.")
        print("[redis_watchlist_seed] Exiting gracefully (no error).")
        return

    try:
        users = list(user_watchlists.items())
        submitted_users = 0
        for i in range(0, len(users), PIPELINE_BATCH):
            chunk = users[i:i + PIPELINE_BATCH]
            pipe = r.pipeline(transaction=False)
            for user_id, movie_ids in chunk:
                key = f"user:{user_id}:watchlist"
                pipe.delete(key)
                if movie_ids:
                    pipe.sadd(key, *movie_ids)
            pipe.execute()
            submitted_users += len(chunk)
        print(f"[redis_watchlist_seed] Done. Mirrored {submitted_users} user watchlists into Redis "
              f"({total_movies} SADD ops across {total_users} keys).")
    except Exception as e:
        print(f"[redis_watchlist_seed] Redis pipeline failed: {e}. "
              f"PGSQL is the source of truth; watchlist reads will fall back to PGSQL.")
        raise


if __name__ == "__main__":
    seed_redis_watchlist()
