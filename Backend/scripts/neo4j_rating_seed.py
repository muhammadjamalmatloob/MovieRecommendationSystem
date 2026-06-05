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

RATINGS_CSV = os.getenv("RATINGS_CSV")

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


def _to_float(val):
    if pd.isna(val):
        return None
    try:
        return float(val)
    except (ValueError, TypeError):
        return None


def seed_neo4j_ratings():
    if not RATINGS_CSV or not os.path.exists(RATINGS_CSV):
        print(f"[neo4j_rating_seed] Missing file: {RATINGS_CSV}")
        return

    print(f"[neo4j_rating_seed] Loading ratings from {RATINGS_CSV}...")
    df = _open_csv(RATINGS_CSV)
    df.columns = [c.strip() for c in df.columns]
    print(f"[neo4j_rating_seed] Parsed {len(df)} rating rows from CSV.")

    valid_user_ids = set()
    valid_movie_ids = set()
    with GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD)) as d:
        with d.session(database=NEO4J_DB) as s:
            for r in s.run("MATCH (u:User) RETURN u.id AS id"):
                valid_user_ids.add(r["id"])
            for r in s.run("MATCH (m:Movie) RETURN m.id AS id"):
                valid_movie_ids.add(r["id"])
    print(f"[neo4j_rating_seed] FK pool (Neo): {len(valid_user_ids)} users, {len(valid_movie_ids)} movies")

    rows = []
    skipped_no_user = 0
    skipped_no_movie = 0
    skipped_invalid = 0
    for _, r in df.iterrows():
        user_id = _to_int(r.get("user_id"))
        movie_id = _to_int(r.get("movie_id"))
        stars = _to_float(r.get("rating"))
        if user_id is None or movie_id is None or stars is None:
            skipped_invalid += 1
            continue
        if user_id not in valid_user_ids:
            skipped_no_user += 1
            continue
        if movie_id not in valid_movie_ids:
            skipped_no_movie += 1
            continue
        ts = r.get("timestamp")
        ts_iso = None
        if pd.notna(ts):
            try:
                ts_iso = pd.to_datetime(ts).to_pydatetime().isoformat()
            except Exception:
                ts_iso = None
        rows.append({
            "user_id": user_id,
            "movie_id": movie_id,
            "stars": float(stars),
            "timestamp": ts_iso or datetime.utcnow().isoformat()
        })

    print(f"[neo4j_rating_seed] Prepared {len(rows)} rows. "
          f"Skipped: no_user={skipped_no_user}, no_movie={skipped_no_movie}, invalid={skipped_invalid}")

    cypher = """
    UNWIND $batch AS r
    MATCH (u:User  {id: r.user_id})
    MATCH (m:Movie {id: r.movie_id})
    MERGE (u)-[rated:RATED]->(m)
    SET rated.stars     = r.stars,
        rated.timestamp = r.timestamp
    """
    submitted = 0
    with GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD)) as d:
        with d.session(database=NEO4J_DB) as s:
            for i in range(0, len(rows), BATCH):
                s.run(cypher, batch=rows[i:i + BATCH])
                submitted += len(rows[i:i + BATCH])
    print(f"[neo4j_rating_seed] Done. Submitted {submitted} RATED rows.")


if __name__ == "__main__":
    seed_neo4j_ratings()
