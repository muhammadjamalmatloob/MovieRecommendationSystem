import os
import sys
import pandas as pd
from datetime import datetime
from dotenv import load_dotenv
from pathlib import Path
from neo4j import GraphDatabase
from pymongo import MongoClient

script_dir = Path(__file__).resolve().parent
base_dir = script_dir.parent
env_path = base_dir / ".env"
sys.path.insert(0, str(base_dir))
load_dotenv(dotenv_path=env_path)

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")
NEO4J_DB = "moviedb"
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "movie_db")

REVIEW_LIKES_CSV = os.getenv("REVIEW_LIKES_CSV")

NEO_BATCH = 500
MONGO_BATCH = 1000


def _open_csv(csv_path, **kwargs):
    import io
    with open(csv_path, "r", encoding="utf-8", errors="replace") as f:
        return pd.read_csv(io.StringIO(f.read()), **kwargs)


def _to_int(val):
    if pd.isna(val):
        return None
    try:
        return int(float(val))
    except (ValueError, TypeError):
        return None


def _phase_a_create_neo_edges(df):
    print("[neo4j_likes_seed] Phase A: creating [:LIKED] edges in Neo4j...")

    valid_user_ids = set()
    valid_review_ids = set()
    with GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD)) as d:
        with d.session(database=NEO4J_DB) as s:
            for r in s.run("MATCH (u:User) RETURN u.id AS id"):
                valid_user_ids.add(r["id"])
            for r in s.run("MATCH (rev:Review) RETURN rev.review_id AS id"):
                valid_review_ids.add(r["id"])
    print(f"[neo4j_likes_seed] FK pool (Neo): {len(valid_user_ids)} users, {len(valid_review_ids)} reviews")

    rows = []
    skipped_no_user = 0
    skipped_no_review = 0
    skipped_invalid = 0
    for _, r in df.iterrows():
        user_id = _to_int(r.get("user_id"))
        review_id = _to_int(r.get("review_id"))
        if user_id is None or review_id is None:
            skipped_invalid += 1
            continue
        if user_id not in valid_user_ids:
            skipped_no_user += 1
            continue
        if review_id not in valid_review_ids:
            skipped_no_review += 1
            continue
        rows.append({
            "user_id": user_id,
            "review_id": review_id,
            "timestamp": datetime.utcnow().isoformat()
        })

    print(f"[neo4j_likes_seed] Prepared {len(rows)} edges. "
          f"Skipped: no_user={skipped_no_user}, no_review={skipped_no_review}, invalid={skipped_invalid}")

    cypher = """
    UNWIND $batch AS l
    MATCH (u:User         {id: l.user_id})
    MATCH (rev:Review     {review_id: l.review_id})
    MERGE (u)-[liked:LIKED]->(rev)
    SET liked.timestamp = l.timestamp
    """
    submitted = 0
    with GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD)) as d:
        with d.session(database=NEO4J_DB) as s:
            for i in range(0, len(rows), NEO_BATCH):
                s.run(cypher, batch=rows[i:i + NEO_BATCH])
                submitted += len(rows[i:i + NEO_BATCH])
    print(f"[neo4j_likes_seed] Phase A done. Submitted {submitted} LIKED edges.")


def _phase_b_update_mongo_counts(df):
    from pymongo import UpdateOne

    print("[neo4j_likes_seed] Phase B: updating MongoDB review likes_count...")
    counts = df.groupby("review_id").size().reset_index(name="count")
    counts = counts[counts["review_id"].notna()]
    counts["review_id"] = counts["review_id"].astype(int)
    print(f"[neo4j_likes_seed] Distinct review_ids in likes CSV: {len(counts)}")

    client = MongoClient(MONGO_URI)
    reviews = client[MONGO_DB_NAME]["reviews"]

    bulk_ops = []
    submitted = 0
    for _, r in counts.iterrows():
        bulk_ops.append(UpdateOne(
            {"review_id": int(r["review_id"])},
            {"$set": {"likes_count": int(r["count"])}},
            upsert=False
        ))
        if len(bulk_ops) >= MONGO_BATCH:
            reviews.bulk_write(bulk_ops, ordered=False)
            submitted += len(bulk_ops)
            bulk_ops = []
    if bulk_ops:
        reviews.bulk_write(bulk_ops, ordered=False)
        submitted += len(bulk_ops)
    print(f"[neo4j_likes_seed] Phase B done. Submitted {submitted} Mongo updates.")
    client.close()


def seed_neo4j_likes():
    if not REVIEW_LIKES_CSV or not os.path.exists(REVIEW_LIKES_CSV):
        print(f"[neo4j_likes_seed] Missing file: {REVIEW_LIKES_CSV}")
        return

    print(f"[neo4j_likes_seed] Loading review-likes from {REVIEW_LIKES_CSV}...")
    df = _open_csv(REVIEW_LIKES_CSV)
    df.columns = [c.strip() for c in df.columns]
    df = df.dropna(subset=["user_id", "review_id"])
    df["user_id"] = df["user_id"].astype(int)
    df["review_id"] = df["review_id"].astype(int)
    print(f"[neo4j_likes_seed] Parsed {len(df)} like rows from CSV.")

    _phase_a_create_neo_edges(df)
    _phase_b_update_mongo_counts(df)
    print("[neo4j_likes_seed] Done.")


if __name__ == "__main__":
    seed_neo4j_likes()
