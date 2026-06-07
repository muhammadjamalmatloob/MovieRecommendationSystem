import os
import sys
import pandas as pd
from datetime import datetime
from dotenv import load_dotenv
from pathlib import Path
from neo4j import GraphDatabase

script_dir = Path(__file__).resolve().parent
base_dir = script_dir.parent
env_path = base_dir / ".env"
sys.path.insert(0, str(base_dir))
load_dotenv(dotenv_path=env_path)

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")
NEO4J_DB = "moviedb"

REVIEWS_CSV_UPDATED = os.getenv("REVIEWS_CSV_UPDATED") or os.getenv("REVIEWS_CSV")

BATCH = 500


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


def _to_iso(val):
    if pd.isna(val):
        return None
    try:
        return pd.to_datetime(val).to_pydatetime().isoformat()
    except Exception:
        return None


def link_reviews_to_graph():
    if not REVIEWS_CSV_UPDATED or not os.path.exists(REVIEWS_CSV_UPDATED):
        print(f"[neo4j_review_linker] Missing file: {REVIEWS_CSV_UPDATED}")
        return

    print(f"[neo4j_review_linker] Loading reviews from {REVIEWS_CSV_UPDATED}...")
    df = _open_csv(REVIEWS_CSV_UPDATED, on_bad_lines="skip", engine="python")
    df.columns = [c.strip() for c in df.columns]
    print(f"[neo4j_review_linker] Parsed {len(df)} review rows from CSV.")

    valid_user_ids = set()
    valid_movie_ids = set()
    with GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD)) as d:
        with d.session(database=NEO4J_DB) as s:
            for r in s.run("MATCH (u:User) RETURN u.id AS id"):
                valid_user_ids.add(r["id"])
            for r in s.run("MATCH (m:Movie) RETURN m.id AS id"):
                valid_movie_ids.add(r["id"])
    print(f"[neo4j_review_linker] FK pool (Neo): {len(valid_user_ids)} users, {len(valid_movie_ids)} movies")

    rows = []
    skipped_no_user = 0
    skipped_no_movie = 0
    skipped_invalid = 0
    for _, r in df.iterrows():
        review_id = _to_int(r.get("review_id"))
        user_id = _to_int(r.get("user_id"))
        movie_id = _to_int(r.get("movie_id"))
        if review_id is None or user_id is None or movie_id is None:
            skipped_invalid += 1
            continue
        if user_id not in valid_user_ids:
            skipped_no_user += 1
            continue
        if movie_id not in valid_movie_ids:
            skipped_no_movie += 1
            continue
        rows.append({
            "review_id": review_id,
            "user_id": user_id,
            "movie_id": movie_id,
            "tmdb_id": _to_int(r.get("tmdb_id")),
            "sentiment": _to_int(r.get("sentiment_result")),
            "created_at": _to_iso(r.get("created_at")) or datetime.utcnow().isoformat()
        })

    print(f"[neo4j_review_linker] Prepared {len(rows)} rows. "
          f"Skipped: no_user={skipped_no_user}, no_movie={skipped_no_movie}, invalid={skipped_invalid}")

    cypher = """
    UNWIND $batch AS r
    MATCH (u:User  {id: r.user_id})
    MATCH (m:Movie {id: r.movie_id})
    MERGE (rev:Review {review_id: r.review_id})
    SET rev.sentiment  = r.sentiment,
        rev.tmdb_id    = r.tmdb_id,
        rev.created_at = r.created_at
    MERGE (rev)-[:ABOUT_MOVIE]->(m)
    MERGE (u)-[:WROTE]->(rev)
    """
    inserted = 0
    with GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD)) as d:
        with d.session(database=NEO4J_DB) as s:
            for i in range(0, len(rows), BATCH):
                s.run(cypher, batch=rows[i:i + BATCH])
                inserted += len(rows[i:i + BATCH])
    print(f"[neo4j_review_linker] Done. Submitted {inserted} rows.")


if __name__ == "__main__":
    link_reviews_to_graph()
