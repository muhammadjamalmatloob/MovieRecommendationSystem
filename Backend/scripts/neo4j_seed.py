import os
import sys
import json
import pandas as pd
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

MOVIES_UPDATED_CSV = os.getenv("MOVIES_UPDATED_CSV") or os.getenv("MOVIES_CSV")
GENRES_CSV = os.getenv("GENRES_CSV")
MOVIE_GENRES_CSV = os.getenv("MOVIE_GENRES_CSV")
KEYWORDS_CSV = os.getenv("KEYWORDS_CSV")
CREDITS_CSV = os.getenv("CREDITS_CSV")
USERS_CSV = os.getenv("USERS_CSV")
USER_FRIENDS_CSV = os.getenv("USER_FRIENDS_CSV")

BATCH = 200


def _safe_json(val):
    if pd.isna(val) or not isinstance(val, str):
        return []
    try:
        return json.loads(val.replace("'", '"'))
    except Exception:
        return []


def _open_csv(csv_path, **kwargs):
    """Open a CSV file with UTF-8 + replace errors, then return a pandas DataFrame.

    Pandas 3.0+ removed the `errors` argument from read_csv; we wrap the file
    in a TextIOWrapper with errors='replace' to handle the 4 corrupted bytes
    found in keywords.csv.
    """
    import io
    with open(csv_path, "r", encoding="utf-8", errors="replace") as f:
        return pd.read_csv(io.StringIO(f.read()), **kwargs)


def _to_int(val, default=None):
    if pd.isna(val):
        return default
    try:
        return int(float(val))
    except (ValueError, TypeError):
        return default


def _to_str_or_none(val):
    if pd.isna(val):
        return None
    s = str(val).strip()
    return s if s else None


def _create_constraints(driver):
    constraints = [
        "CREATE CONSTRAINT IF NOT EXISTS FOR (m:Movie)    REQUIRE m.id        IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (m:Movie)    REQUIRE m.tmdb_id   IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (u:User)     REQUIRE u.id        IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (g:Genre)    REQUIRE g.id        IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (k:Keyword)  REQUIRE k.name      IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (a:Actor)    REQUIRE a.id        IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (d:Director) REQUIRE d.id        IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (r:Review)   REQUIRE r.review_id IS UNIQUE",
    ]
    with driver.session(database=NEO4J_DB) as s:
        for c in constraints:
            s.run(c)
    print("[neo4j_seed] Constraints ensured (8).")


def _create_indexes(driver):
    indexes = [
        "CREATE INDEX IF NOT EXISTS FOR (m:Movie) ON (m.tmdb_id)",
        "CREATE INDEX IF NOT EXISTS FOR (m:Movie) ON (m.id)",
        "CREATE INDEX IF NOT EXISTS FOR (u:User)  ON (u.id)",
    ]
    with driver.session(database=NEO4J_DB) as s:
        for i in indexes:
            s.run(i)
    print("[neo4j_seed] Indexes ensured (3).")


def _seed_movies(driver, csv_path):
    print(f"[neo4j_seed] (1/7) Seeding Movie nodes from {csv_path}...")
    df = _open_csv(csv_path)
    df.columns = [c.strip() for c in df.columns]
    df['id'] = pd.to_numeric(df['id'], errors='coerce')
    df = df.dropna(subset=['id', 'title'])
    df['id'] = df['id'].astype(int)
    df = df.drop_duplicates(subset=['id'])

    rows = []
    for _, r in df.iterrows():
        rows.append({
            "id": int(r['id']),
            "tmdb_id": _to_int(r.get('tmdb_id')),
            "title": str(r['title']).strip(),
            "tagline": _to_str_or_none(r.get('tagline')),
            "overview": _to_str_or_none(r.get('overview')),
            "language": _to_str_or_none(r.get('language')) or "English",
            "avg_rating": float(r.get('avg_rating')) if pd.notna(r.get('avg_rating')) else 0.0,
            "ratings_count": _to_int(r.get('ratings_count')) or 0,
            "review_count": _to_int(r.get('review_count')) or 0,
            "poster_url": _to_str_or_none(r.get('poster_url')),
        })

    cypher = """
    UNWIND $batch AS row
    MERGE (m:Movie {id: row.id})
    SET m.tmdb_id      = row.tmdb_id,
        m.title        = row.title,
        m.tagline      = row.tagline,
        m.overview     = row.overview,
        m.language     = row.language,
        m.avg_rating   = row.avg_rating,
        m.ratings_count= row.ratings_count,
        m.review_count = row.review_count,
        m.poster_url   = row.poster_url
    """
    with driver.session(database=NEO4J_DB) as s:
        for i in range(0, len(rows), BATCH):
            s.run(cypher, batch=rows[i:i + BATCH])
    print(f"[neo4j_seed]   -> {len(rows)} Movie nodes.")


def _seed_genres(driver, csv_path):
    print(f"[neo4j_seed] (2/7) Seeding Genre nodes from {csv_path}...")
    df = _open_csv(csv_path)
    df.columns = [c.strip() for c in df.columns]
    rows = [{"id": int(r['id']), "name": str(r['name']).strip()}
            for _, r in df.iterrows() if pd.notna(r['name'])]
    cypher = """
    UNWIND $batch AS row
    MERGE (g:Genre {id: row.id})
    SET g.name = row.name
    """
    with driver.session(database=NEO4J_DB) as s:
        for i in range(0, len(rows), BATCH):
            s.run(cypher, batch=rows[i:i + BATCH])
    print(f"[neo4j_seed]   -> {len(rows)} Genre nodes.")


def _seed_movie_genres(driver, csv_path):
    print(f"[neo4j_seed] (3/7) Seeding HAS_GENRE edges from {csv_path}...")
    df = _open_csv(csv_path)
    df.columns = [c.strip() for c in df.columns]
    rows = []
    seen = set()
    for _, r in df.iterrows():
        try:
            mid, gid = int(r['movie_id']), int(r['genre_id'])
        except (ValueError, TypeError, KeyError):
            continue
        if (mid, gid) in seen:
            continue
        seen.add((mid, gid))
        rows.append({"movie_id": mid, "genre_id": gid})
    cypher = """
    UNWIND $batch AS row
    MATCH (m:Movie {id: row.movie_id})
    MATCH (g:Genre  {id: row.genre_id})
    MERGE (m)-[:HAS_GENRE]->(g)
    """
    with driver.session(database=NEO4J_DB) as s:
        for i in range(0, len(rows), BATCH):
            s.run(cypher, batch=rows[i:i + BATCH])
    print(f"[neo4j_seed]   -> {len(rows)} HAS_GENRE merge attempts (MATCH skips non-existent nodes).")


def _seed_keywords(driver, csv_path, pgsql_movie_tmdb_ids):
    print(f"[neo4j_seed] (4/7) Seeding HAS_KEYWORD edges from {csv_path}...")
    df = _open_csv(csv_path, on_bad_lines="skip", engine="python")
    df.columns = [c.strip() for c in df.columns]
    rows = []
    skipped_no_movie = 0
    for _, r in df.iterrows():
        tmdb_id = _to_int(r.get('tmdb_id'))
        if tmdb_id is None or tmdb_id not in pgsql_movie_tmdb_ids:
            skipped_no_movie += 1
            continue
        kws = _safe_json(r.get('keywords'))
        for kw in kws:
            name = kw.get('name') if isinstance(kw, dict) else None
            if not name:
                continue
            rows.append({"tmdb_id": tmdb_id, "name": str(name).strip()})
    cypher = """
    UNWIND $batch AS row
    MATCH (m:Movie {tmdb_id: row.tmdb_id})
    MERGE (k:Keyword {name: row.name})
    MERGE (m)-[:HAS_KEYWORD]->(k)
    """
    with driver.session(database=NEO4J_DB) as s:
        for i in range(0, len(rows), BATCH):
            s.run(cypher, batch=rows[i:i + BATCH])
    print(f"[neo4j_seed]   -> {len(rows)} HAS_KEYWORD edges (skipped {skipped_no_movie} rows no_movie).")


def _seed_credits(driver, csv_path, pgsql_movie_tmdb_ids):
    print(f"[neo4j_seed] (5/7) Seeding Actor/Director nodes + edges from {csv_path}...")
    df = _open_csv(csv_path, usecols=['cast', 'crew', 'tmdb_id'], on_bad_lines="skip", engine="python")
    actor_rows = []
    director_rows = []
    skipped_no_movie = 0
    for _, r in df.iterrows():
        tmdb_id = _to_int(r.get('tmdb_id'))
        if tmdb_id is None or tmdb_id not in pgsql_movie_tmdb_ids:
            skipped_no_movie += 1
            continue
        cast_list = _safe_json(r.get('cast'))[:10]
        for c in cast_list:
            if not isinstance(c, dict):
                continue
            cid = c.get('id')
            if cid is None:
                continue
            actor_rows.append({
                "id": int(cid),
                "name": str(c.get('name', '')).strip(),
                "character": str(c.get('character', '')).strip(),
                "order": int(c.get('order', 0)) if c.get('order') is not None else 0,
                "tmdb_id": tmdb_id
            })
        crew_list = _safe_json(r.get('crew'))
        for cr in crew_list:
            if not isinstance(cr, dict) or cr.get('job') != 'Director':
                continue
            did = cr.get('id')
            if did is None:
                continue
            director_rows.append({
                "id": int(did),
                "name": str(cr.get('name', '')).strip(),
                "tmdb_id": tmdb_id
            })

    actor_cypher = """
    UNWIND $batch AS row
    MATCH (m:Movie {tmdb_id: row.tmdb_id})
    MERGE (a:Actor {id: row.id})
    SET a.name = row.name
    MERGE (a)-[r:ACTED_IN]->(m)
    SET r.character_name = row.character, r.billing_order = row.order
    """
    director_cypher = """
    UNWIND $batch AS row
    MATCH (m:Movie {tmdb_id: row.tmdb_id})
    MERGE (d:Director {id: row.id})
    SET d.name = row.name
    MERGE (d)-[:DIRECTED]->(m)
    """
    with driver.session(database=NEO4J_DB) as s:
        for i in range(0, len(actor_rows), BATCH):
            s.run(actor_cypher, batch=actor_rows[i:i + BATCH])
        for i in range(0, len(director_rows), BATCH):
            s.run(director_cypher, batch=director_rows[i:i + BATCH])
    print(f"[neo4j_seed]   -> {len(actor_rows)} ACTED_IN, {len(director_rows)} DIRECTED "
          f"(skipped {skipped_no_movie} rows no_movie).")


def _seed_users(driver, csv_path):
    print(f"[neo4j_seed] (6/7) Seeding User nodes from {csv_path}...")
    df = _open_csv(csv_path)
    df.columns = [c.strip() for c in df.columns]
    rows = []
    for _, r in df.iterrows():
        try:
            uid = int(r['id'])
        except (ValueError, TypeError, KeyError):
            continue
        first = _to_str_or_none(r.get('first_name')) or ""
        last = _to_str_or_none(r.get('last_name')) or ""
        full_name = f"{first} {last}".strip()
        rows.append({
            "id": uid,
            "username": _to_str_or_none(r.get('username')) or f"user{uid}",
            "name": full_name
        })
    cypher = """
    UNWIND $batch AS row
    MERGE (u:User {id: row.id})
    SET u.username = row.username, u.name = row.name
    """
    with driver.session(database=NEO4J_DB) as s:
        for i in range(0, len(rows), BATCH):
            s.run(cypher, batch=rows[i:i + BATCH])
    print(f"[neo4j_seed]   -> {len(rows)} User nodes.")


def _seed_friendships(driver, csv_path):
    print(f"[neo4j_seed] (7/7) Seeding FRIENDS_WITH edges from {csv_path}...")
    df = _open_csv(csv_path)
    df.columns = [c.strip() for c in df.columns]
    rows = []
    for _, r in df.iterrows():
        try:
            u1, u2 = int(r['userId_1']), int(r['userId_2'])
        except (ValueError, TypeError, KeyError):
            continue
        rows.append({"u1": u1, "u2": u2})
    cypher = """
    UNWIND $batch AS row
    MATCH (a:User {id: row.u1}), (b:User {id: row.u2})
    MERGE (a)-[:FRIENDS_WITH]->(b)
    MERGE (b)-[:FRIENDS_WITH]->(a)
    """
    with driver.session(database=NEO4J_DB) as s:
        for i in range(0, len(rows), BATCH):
            s.run(cypher, batch=rows[i:i + BATCH])
    print(f"[neo4j_seed]   -> {len(rows) * 2} FRIENDS_WITH edges (bidirectional).")


def seed_neo4j():
    paths = {
        "MOVIES_UPDATED_CSV": MOVIES_UPDATED_CSV,
        "GENRES_CSV": GENRES_CSV,
        "MOVIE_GENRES_CSV": MOVIE_GENRES_CSV,
        "KEYWORDS_CSV": KEYWORDS_CSV,
        "CREDITS_CSV": CREDITS_CSV,
        "USERS_CSV": USERS_CSV,
        "USER_FRIENDS_CSV": USER_FRIENDS_CSV,
    }
    for name, path in paths.items():
        if not path or not os.path.exists(path):
            print(f"[neo4j_seed] Missing {name}: {path}")
            return

    from database.pgsql_database import SessionLocal
    from models.pgsql_models import Movies

    print("[neo4j_seed] Loading PGSQL movie tmdb_id bridge for FK check...")
    db = SessionLocal()
    try:
        pgsql_movie_tmdb_ids = {m.tmdb_id for m in db.query(Movies.tmdb_id).all() if m.tmdb_id is not None}
    finally:
        db.close()
    print(f"[neo4j_seed] PGSQL has {len(pgsql_movie_tmdb_ids)} movies with tmdb_id.")

    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    try:
        _create_constraints(driver)
        _create_indexes(driver)
        _seed_movies(driver, MOVIES_UPDATED_CSV)
        _seed_genres(driver, GENRES_CSV)
        _seed_movie_genres(driver, MOVIE_GENRES_CSV)
        _seed_keywords(driver, KEYWORDS_CSV, pgsql_movie_tmdb_ids)
        _seed_credits(driver, CREDITS_CSV, pgsql_movie_tmdb_ids)
        _seed_users(driver, USERS_CSV)
        _seed_friendships(driver, USER_FRIENDS_CSV)
        print("[neo4j_seed] Done.")
    finally:
        driver.close()


if __name__ == "__main__":
    seed_neo4j()
