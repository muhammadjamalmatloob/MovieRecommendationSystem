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

USER_FRIEND_REQUESTS_CSV = os.getenv("USER_FRIEND_REQUESTS_CSV")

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


def seed_neo4j_friend_requests():
    if not USER_FRIEND_REQUESTS_CSV or not os.path.exists(USER_FRIEND_REQUESTS_CSV):
        print(f"[neo4j_friend_request_seed] Missing file: {USER_FRIEND_REQUESTS_CSV}")
        return

    print(f"[neo4j_friend_request_seed] Loading friend requests from {USER_FRIEND_REQUESTS_CSV}...")
    df = _open_csv(USER_FRIEND_REQUESTS_CSV, on_bad_lines="skip", engine="python")
    df.columns = [c.strip() for c in df.columns]
    print(f"[neo4j_friend_request_seed] Parsed {len(df)} request rows from CSV.")

    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    try:
        valid_user_ids = set()
        with driver.session(database=NEO4J_DB) as s:
            for r in s.run("MATCH (u:User) RETURN u.id AS id"):
                valid_user_ids.add(r["id"])
        print(f"[neo4j_friend_request_seed] FK pool: {len(valid_user_ids)} users")

        rows = []
        skipped_self = 0
        skipped_no_user = 0
        skipped_invalid = 0
        for _, r in df.iterrows():
            requester = _to_int(r.get("requester_id"))
            recipient = _to_int(r.get("recipient_id"))
            if requester is None or recipient is None:
                skipped_invalid += 1
                continue
            if requester == recipient:
                skipped_self += 1
                continue
            if requester not in valid_user_ids or recipient not in valid_user_ids:
                skipped_no_user += 1
                continue
            rows.append({
                "requester": requester,
                "recipient": recipient
            })

        print(f"[neo4j_friend_request_seed] Prepared {len(rows)} valid requests "
              f"(self={skipped_self}, no_user={skipped_no_user}, invalid={skipped_invalid})")

        cypher = """
        UNWIND $batch AS row
        MATCH (requester:User {id: row.requester})
        MATCH (recipient:User {id: row.recipient})
        WHERE NOT (requester)-[:FRIENDS_WITH]->(recipient)
          AND NOT (requester)-[:FRIEND_REQUESTED]->(recipient)
        MERGE (requester)-[r:FRIEND_REQUESTED]->(recipient)
        ON CREATE SET r.timestamp = datetime()
        RETURN count(r) AS created
        """
        submitted = 0
        with driver.session(database=NEO4J_DB) as s:
            for i in range(0, len(rows), BATCH):
                chunk = rows[i:i + BATCH]
                result = s.run(cypher, batch=chunk).single()
                if result:
                    submitted += int(result["created"] or 0)
        print(f"[neo4j_friend_request_seed] Done. Created {submitted} [:FRIEND_REQUESTED] edges.")
    finally:
        driver.close()


if __name__ == "__main__":
    seed_neo4j_friend_requests()
