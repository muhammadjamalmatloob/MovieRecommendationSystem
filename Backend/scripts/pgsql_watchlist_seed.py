import os
import sys
import random
import pandas as pd
from dotenv import load_dotenv
from pathlib import Path
from datetime import datetime, timedelta
from sqlalchemy.dialects.postgresql import insert as pg_insert

script_dir = Path(__file__).resolve().parent
base_dir = script_dir.parent
env_path = base_dir / '.env'
sys.path.insert(0, str(base_dir))
load_dotenv(dotenv_path=env_path)

REVIEWS_CSV_UPDATED = os.getenv("REVIEWS_CSV_UPDATED") or os.getenv("REVIEWS_CSV")
RATINGS_CSV = os.getenv("RATINGS_CSV")


def _random_past_timestamp(now: datetime) -> datetime:
    return now - timedelta(
        days=random.randint(0, 730),
        hours=random.randint(0, 23),
        minutes=random.randint(0, 59),
        seconds=random.randint(0, 59)
    )


def seed_pgsql_watchlists():
    if not REVIEWS_CSV_UPDATED or not os.path.exists(REVIEWS_CSV_UPDATED):
        print(f"[pgsql_watchlist_seed] Missing reviews file: {REVIEWS_CSV_UPDATED}")
        return
    if not RATINGS_CSV or not os.path.exists(RATINGS_CSV):
        print(f"[pgsql_watchlist_seed] Missing ratings file: {RATINGS_CSV}")
        return

    from database.pgsql_database import SessionLocal, engine, Base
    from models.pgsql_models import UserWatchlists, Users, Movies

    print(f"[pgsql_watchlist_seed] Ensuring PGSQL schema exists...")
    Base.metadata.create_all(bind=engine)

    print(f"[pgsql_watchlist_seed] Loading reviews from {REVIEWS_CSV_UPDATED}...")
    reviews_df = pd.read_csv(REVIEWS_CSV_UPDATED, on_bad_lines='skip', engine='python')
    reviews_df.columns = [c.strip() for c in reviews_df.columns]
    print(f"[pgsql_watchlist_seed] Loading ratings from {RATINGS_CSV}...")
    ratings_df = pd.read_csv(RATINGS_CSV)
    ratings_df.columns = [c.strip() for c in ratings_df.columns]
    print(f"[pgsql_watchlist_seed] reviews={len(reviews_df)}, ratings={len(ratings_df)}")

    from_reviews = reviews_df[['user_id', 'movie_id']].drop_duplicates()
    from_ratings = ratings_df[['user_id', 'movie_id']].drop_duplicates()
    union_df = pd.concat([from_reviews, from_ratings], ignore_index=True).drop_duplicates()
    union_df = union_df.dropna(subset=['user_id', 'movie_id'])
    union_df = union_df[union_df['user_id'].astype(str).str.match(r'^\d+$', na=False)]
    union_df = union_df[union_df['movie_id'].astype(str).str.match(r'^\d+$', na=False)]
    union_df['user_id'] = union_df['user_id'].astype(int)
    union_df['movie_id'] = union_df['movie_id'].astype(int)
    print(f"[pgsql_watchlist_seed] Unique (user_id, movie_id) pairs: {len(union_df)}")

    db = SessionLocal()
    try:
        existing = db.query(UserWatchlists).count()
        if existing > 0:
            print(f"[pgsql_watchlist_seed] user_watchlists already has {existing} rows. Skipping (idempotent).")
            return

        valid_user_ids = {u.id for u in db.query(Users.id).all()}
        valid_movie_ids = {m.id for m in db.query(Movies.id).all()}
        print(f"[pgsql_watchlist_seed] FK pool: {len(valid_user_ids)} users, {len(valid_movie_ids)} movies")

        rows = []
        skipped_no_user = 0
        skipped_no_movie = 0
        now = datetime.now()
        for _, r in union_df.iterrows():
            uid = int(r['user_id'])
            mid = int(r['movie_id'])
            if uid not in valid_user_ids:
                skipped_no_user += 1
                continue
            if mid not in valid_movie_ids:
                skipped_no_movie += 1
                continue
            rows.append({
                "user_id": uid,
                "movie_id": mid,
                "added_at": _random_past_timestamp(now)
            })

        print(f"[pgsql_watchlist_seed] Inserting {len(rows)} watchlist rows "
              f"(skipped: no_user={skipped_no_user}, no_movie={skipped_no_movie})...")

        BATCH = 1000
        submitted = 0
        for i in range(0, len(rows), BATCH):
            chunk = rows[i:i + BATCH]
            stmt = pg_insert(UserWatchlists.__table__).values(chunk)
            stmt = stmt.on_conflict_do_nothing(index_elements=['user_id', 'movie_id'])
            db.execute(stmt)
            submitted += len(chunk)
        db.commit()

        final = db.query(UserWatchlists).count()
        print(f"[pgsql_watchlist_seed] Done. user_watchlists={final} (this run submitted {submitted} rows; ON CONFLICT rowcount unreliable so we report submitted count)")

    except Exception as e:
        db.rollback()
        print(f"[pgsql_watchlist_seed] Error: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_pgsql_watchlists()
