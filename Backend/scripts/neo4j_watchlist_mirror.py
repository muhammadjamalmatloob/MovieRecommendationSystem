import os
import sys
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

BATCH = 500


def mirror_watchlist_to_neo4j():
    from database.pgsql_database import SessionLocal
    from models.pgsql_models import UserWatchlists

    print("[neo4j_watchlist_mirror] Loading watchlist rows from PGSQL...")
    db = SessionLocal()
    try:
        rows_pg = db.query(UserWatchlists).all()
    finally:
        db.close()
    print(f"[neo4j_watchlist_mirror] Read {len(rows_pg)} watchlist rows from PGSQL.")

    valid_user_ids = set()
    valid_movie_ids = set()
    with GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD)) as d:
        with d.session(database=NEO4J_DB) as s:
            for r in s.run("MATCH (u:User) RETURN u.id AS id"):
                valid_user_ids.add(r["id"])
            for r in s.run("MATCH (m:Movie) RETURN m.id AS id"):
                valid_movie_ids.add(r["id"])
    print(f"[neo4j_watchlist_mirror] FK pool (Neo): {len(valid_user_ids)} users, {len(valid_movie_ids)} movies")

    rows = []
    skipped_no_user = 0
    skipped_no_movie = 0
    for r in rows_pg:
        if r.user_id not in valid_user_ids:
            skipped_no_user += 1
            continue
        if r.movie_id not in valid_movie_ids:
            skipped_no_movie += 1
            continue
        rows.append({
            "user_id": r.user_id,
            "movie_id": r.movie_id,
            "added_at": r.added_at.isoformat() if r.added_at else None
        })

    print(f"[neo4j_watchlist_mirror] Prepared {len(rows)} edges. "
          f"Skipped: no_user={skipped_no_user}, no_movie={skipped_no_movie}")

    cypher = """
    UNWIND $batch AS w
    MATCH (u:User  {id: w.user_id})
    MATCH (m:Movie {id: w.movie_id})
    MERGE (u)-[wants:WANT_TO_WATCH]->(m)
    SET wants.added_at = w.added_at
    """
    submitted = 0
    with GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD)) as d:
        with d.session(database=NEO4J_DB) as s:
            for i in range(0, len(rows), BATCH):
                s.run(cypher, batch=rows[i:i + BATCH])
                submitted += len(rows[i:i + BATCH])
    print(f"[neo4j_watchlist_mirror] Done. Submitted {submitted} WANT_TO_WATCH edges.")


if __name__ == "__main__":
    mirror_watchlist_to_neo4j()
