import os
import sys
import random
import pandas as pd
from pymongo import MongoClient, ASCENDING
from pymongo.errors import BulkWriteError
from dotenv import load_dotenv
from pathlib import Path
from datetime import datetime, timedelta

script_dir = Path(__file__).resolve().parent
base_dir = script_dir.parent
env_path = base_dir / ".env"
sys.path.insert(0, str(base_dir))
load_dotenv(dotenv_path=env_path)

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "movie_db")
REVIEWS_CSV_UPDATED = os.getenv("REVIEWS_CSV_UPDATED") or os.getenv("REVIEWS_CSV")

_SENTIMENT_LABEL = {1: "Positive", 0: "Negative"}


def _random_past_timestamp(now: datetime) -> datetime:
    return now - timedelta(
        days=random.randint(0, 730),
        hours=random.randint(0, 23),
        minutes=random.randint(0, 59),
        seconds=random.randint(0, 59),
    )


def _to_int_or_none(val):
    if pd.isna(val):
        return None
    try:
        return int(float(val))
    except (ValueError, TypeError):
        return None


def seed_mongodb_reviews():
    if not REVIEWS_CSV_UPDATED or not os.path.exists(REVIEWS_CSV_UPDATED):
        print(f"[mongodb_seed] Missing file: {REVIEWS_CSV_UPDATED}")
        return

    from database.pgsql_database import SessionLocal
    from models.pgsql_models import Users, Movies

    print(f"[mongodb_seed] Loading valid PGSQL user/movie IDs for FK check...")
    db = SessionLocal()
    try:
        valid_user_ids = {u.id for u in db.query(Users.id).all()}
        valid_movie_ids = {m.id for m in db.query(Movies.id).all()}
    finally:
        db.close()
    print(f"[mongodb_seed] FK pool: {len(valid_user_ids)} users, {len(valid_movie_ids)} movies")

    print(f"[mongodb_seed] Loading reviews from {REVIEWS_CSV_UPDATED}...")
    df = pd.read_csv(REVIEWS_CSV_UPDATED, on_bad_lines="skip", engine="python")
    df.columns = [c.strip() for c in df.columns]
    if "review" in df.columns and "review_text" not in df.columns:
        df = df.rename(columns={"review": "review_text"})
    print(f"[mongodb_seed] Parsed {len(df)} review rows from CSV.")

    print(f"[mongodb_seed] Connecting to MongoDB at {MONGO_URI} (db={MONGO_DB_NAME})...")
    client = MongoClient(MONGO_URI)
    db_mongo = client[MONGO_DB_NAME]
    reviews_coll = db_mongo["reviews"]

    print("[mongodb_seed] Clearing existing reviews collection (full refresh)...")
    reviews_coll.delete_many({})

    sent_pos, sent_neg = 0, 0
    skipped_no_user, skipped_no_movie, skipped_invalid = 0, 0, 0
    now = datetime.now()
    documents = []
    seen_review_ids = set()
    dup_review_ids = 0

    for _, row in df.iterrows():
        try:
            review_id = _to_int_or_none(row.get("review_id"))
            user_id = _to_int_or_none(row.get("user_id"))
            movie_id = _to_int_or_none(row.get("movie_id"))
            tmdb_id = _to_int_or_none(row.get("tmdb_id"))
            sentiment = _to_int_or_none(row.get("sentiment_result"))
            review_text = row.get("review_text")
            if review_text is None or (isinstance(review_text, float) and pd.isna(review_text)):
                review_text = ""
            review_text = str(review_text)

            if review_id is None or user_id is None or movie_id is None or sentiment is None:
                skipped_invalid += 1
                continue
            if review_id in seen_review_ids:
                dup_review_ids += 1
                continue
            if user_id not in valid_user_ids:
                skipped_no_user += 1
                continue
            if movie_id not in valid_movie_ids:
                skipped_no_movie += 1
                continue

            seen_review_ids.add(review_id)
            if sentiment == 1:
                sent_pos += 1
            else:
                sent_neg += 1

            documents.append({
                "review_id": review_id,
                "user_id": user_id,
                "movie_id": movie_id,
                "tmdb_id": tmdb_id,
                "review_text": review_text,
                "sentiment_result": sentiment,
                "likes_count": 0,
                "created_at": _random_past_timestamp(now)
            })
        except Exception as e:
            skipped_invalid += 1
            print(f"  [warn] Skipped review row — {e}")

    print(f"[mongodb_seed] Prepared {len(documents)} documents. "
          f"Skipped: no_user={skipped_no_user}, no_movie={skipped_no_movie}, "
          f"invalid={skipped_invalid}, dup_review_id={dup_review_ids}")
    print(f"[mongodb_seed] Sentiment mix: {sent_pos} Positive, {sent_neg} Negative")

    if documents:
        try:
            result = reviews_coll.insert_many(documents, ordered=False)
            inserted = len(result.inserted_ids)
            print(f"[mongodb_seed] Inserted {inserted} review documents.")
        except BulkWriteError as bwe:
            inserted = bwe.details.get("nInserted", 0)
            print(f"[mongodb_seed] Inserted {inserted} review documents (some duplicates skipped by unique index).")

    print("[mongodb_seed] Recreating indexes...")
    for name in ("review_id_1", "movie_id_1", "user_id_1", "tmdb_id_1", "movie_id_1_sentiment_result_1"):
        try:
            reviews_coll.drop_index(name)
        except Exception:
            pass

    reviews_coll.create_index([("review_id", ASCENDING)], unique=True, name="review_id_1")
    reviews_coll.create_index([("movie_id", ASCENDING)], name="movie_id_1")
    reviews_coll.create_index([("user_id", ASCENDING)], name="user_id_1")
    reviews_coll.create_index(
        [("movie_id", ASCENDING), ("sentiment_result", ASCENDING)],
        name="movie_id_1_sentiment_result_1"
    )
    reviews_coll.create_index([("tmdb_id", ASCENDING)], name="tmdb_id_1")

    final_count = reviews_coll.count_documents({})
    index_names = sorted(reviews_coll.index_information().keys())
    print(f"[mongodb_seed] Done. reviews={final_count}, indexes={index_names}")
    client.close()


if __name__ == "__main__":
    seed_mongodb_reviews()
