import os
import sys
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

USER_RECOMMENDATIONS_CSV = os.getenv("USER_RECOMMENDATIONS_CSV")

BATCH = 200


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


def seed_neo4j_recommendations():
    if not USER_RECOMMENDATIONS_CSV or not os.path.exists(USER_RECOMMENDATIONS_CSV):
        print(f"[neo4j_recommendation_seed] Missing file: {USER_RECOMMENDATIONS_CSV}")
        return

    print(f"[neo4j_recommendation_seed] Loading recommendations from {USER_RECOMMENDATIONS_CSV}...")
    df = _open_csv(USER_RECOMMENDATIONS_CSV, on_bad_lines="skip", engine="python")
    df.columns = [c.strip() for c in df.columns]
    print(f"[neo4j_recommendation_seed] Parsed {len(df)} recommendation rows from CSV.")

    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    try:
        valid_user_ids = set()
        valid_movie_ids = set()
        with driver.session(database=NEO4J_DB) as s:
            for r in s.run("MATCH (u:User) RETURN u.id AS id"):
                valid_user_ids.add(r["id"])
            for r in s.run("MATCH (m:Movie) RETURN m.id AS id"):
                valid_movie_ids.add(r["id"])
        print(f"[neo4j_recommendation_seed] FK pool: {len(valid_user_ids)} users, {len(valid_movie_ids)} movies")

        rows = []
        skipped_self = 0
        skipped_no_user = 0
        skipped_no_movie = 0
        skipped_invalid = 0
        for _, r in df.iterrows():
            sender = _to_int(r.get("sender_user_id"))
            recipient = _to_int(r.get("recipient_user_id"))
            movie_id = _to_int(r.get("movie_id"))
            note_raw = r.get("note")
            note = None
            if note_raw is not None and not (isinstance(note_raw, float) and pd.isna(note_raw)):
                note = str(note_raw).strip() or None
            if sender is None or recipient is None or movie_id is None:
                skipped_invalid += 1
                continue
            if sender == recipient:
                skipped_self += 1
                continue
            if sender not in valid_user_ids or recipient not in valid_user_ids:
                skipped_no_user += 1
                continue
            if movie_id not in valid_movie_ids:
                skipped_no_movie += 1
                continue
            rows.append({
                "sender": sender,
                "recipient": recipient,
                "movie_id": movie_id,
                "note": note
            })

        print(f"[neo4j_recommendation_seed] Prepared {len(rows)} valid recommendations "
              f"(self={skipped_self}, no_user={skipped_no_user}, "
              f"no_movie={skipped_no_movie}, invalid={skipped_invalid})")

        cypher = """
        UNWIND $batch AS row
        MATCH (sender:User {id: row.sender})
        MATCH (recipient:User {id: row.recipient})
        MATCH (m:Movie {id: row.movie_id})
        OPTIONAL MATCH (sender)-[existing:RECOMMENDED {movie_id: row.movie_id}]->(recipient)
        WITH sender, recipient, m, existing, row
        WHERE existing IS NULL
        MERGE (sender)-[r:RECOMMENDED {movie_id: row.movie_id}]->(recipient)
        ON CREATE SET r.timestamp = datetime()
        SET r.note = row.note
        RETURN count(r) AS created
        """
        submitted = 0
        with driver.session(database=NEO4J_DB) as s:
            for i in range(0, len(rows), BATCH):
                chunk = rows[i:i + BATCH]
                result = s.run(cypher, batch=chunk).single()
                if result:
                    submitted += int(result["created"] or 0)
        print(f"[neo4j_recommendation_seed] Done. Created {submitted} [:RECOMMENDED] edges.")
    finally:
        driver.close()


if __name__ == "__main__":
    seed_neo4j_recommendations()
