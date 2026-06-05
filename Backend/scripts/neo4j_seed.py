import os
import json
import pandas as pd
from neo4j import GraphDatabase
from dotenv import load_dotenv
from pathlib import Path

script_dir = Path(__file__).resolve().parent
base_dir = script_dir.parent
env_path = base_dir / '.env'

load_dotenv(dotenv_path=env_path)

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")
NEO4J_AUTH = (NEO4J_USER, NEO4J_PASSWORD)

MOVIES_CSV = os.getenv("MOVIES_CSV")
CREDITS_CSV = os.getenv("CREDITS_CSV")
KEYWORDS_CSV = os.getenv("KEYWORDS_CSV")
USERS_CSV = os.getenv("USERS_CSV")


def safe_json_parse(val):
    if pd.isna(val) or not isinstance(val, str):
        return []
    try:
        return json.loads(val.replace("'", '"'))
    except:
        return []


def seed_neo4j():
    all_paths = [MOVIES_CSV, CREDITS_CSV, KEYWORDS_CSV]
    for path in all_paths:
        if not os.path.exists(path):
            print(f"Missing file: {path}")
            return

    driver = GraphDatabase.driver(NEO4J_URI, auth=NEO4J_AUTH)

    with driver.session(database="moviedb") as session:
        print("Configuring Graph Constraints...")
        session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (m:Movie) REQUIRE m.id IS UNIQUE")
        session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (u:User) REQUIRE u.id IS UNIQUE")
        session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (a:Actor) REQUIRE a.id IS UNIQUE")
        session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (d:Director) REQUIRE d.id IS UNIQUE")
        session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (g:Genre) REQUIRE g.name IS UNIQUE")
        session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (k:Keyword) REQUIRE k.name IS UNIQUE")

    # Seed all User nodes from users_record.csv (must exist before friendships)
    if USERS_CSV and os.path.exists(USERS_CSV):
        print(f"Seeding (:User) nodes from {USERS_CSV}...")
        df_u = pd.read_csv(USERS_CSV)
        df_u.columns = [c.strip() for c in df_u.columns]
        user_cypher = """
        UNWIND $batch AS u
        MERGE (user:User {id: u.id})
        SET user.username = u.username, user.name = u.name
        """
        user_batch = []
        with driver.session(database="moviedb") as session:
            for _, row in df_u.iterrows():
                user_batch.append({
                    "id": int(row['userId']),
                    "username": str(row['username']),
                    "name": str(row['name'])
                })
                if len(user_batch) >= 200:
                    session.run(user_cypher, batch=user_batch)
                    user_batch = []
            if user_batch:
                session.run(user_cypher, batch=user_batch)
        print(f"Seeded {len(df_u)} (:User) nodes in Neo4j.")
    else:
        print(f"WARNING: USERS_CSV not found at {USERS_CSV}. Social graph seeding may fail.")

    print("Processing and merging Movie Catalog IDs...")
    df_m = pd.read_csv(MOVIES_CSV, low_memory=False)
    df_c = pd.read_csv(CREDITS_CSV)
    df_k = pd.read_csv(KEYWORDS_CSV)

    for df in [df_m, df_c, df_k]:
        df['id'] = pd.to_numeric(df['id'], errors='coerce')

    df_m = df_m.dropna(subset=['id', 'title'])
    df_m['id'] = df_m['id'].astype(int)

    df_merged = df_m.merge(df_c, on='id', how='left').merge(df_k, on='id', how='left')

    movie_cypher = """
    UNWIND $batch AS data
    MERGE (m:Movie {id: data.id})
    SET m.title = data.title

    WITH m, data
    UNWIND data.genres AS g
    MERGE (genre:Genre {name: g.name})
    ON CREATE SET genre.id = g.id
    MERGE (m)-[:HAS_GENRE]->(genre)

    WITH m, data
    UNWIND data.keywords AS k
    MERGE (kw:Keyword {name: k.name})
    MERGE (m)-[:HAS_KEYWORD]->(kw)

    WITH m, data
    UNWIND data.cast AS act
    MERGE (a:Actor {id: act.id})
    SET a.name = act.name
    MERGE (a)-[:ACTED_IN {character_name: act.character, billing_order: act.order}]->(m)

    WITH m, data
    UNWIND data.crew AS cr
    WITH m, cr WHERE cr.job = "Director"
    MERGE (d:Director {id: cr.id})
    SET d.name = cr.name
    MERGE (d)-[:DIRECTED]->(m)
    """

    print("Streaming catalog metadata structure to Neo4j...")
    batch = []
    with driver.session(database="moviedb") as session:
        for _, row in df_merged.iterrows():
            cast_list = safe_json_parse(row.get('cast'))[:5]
            crew_list = safe_json_parse(row.get('crew'))
            genres = safe_json_parse(row.get('genres'))
            keywords = safe_json_parse(row.get('keywords'))

            batch.append({
                "id": int(row['id']),
                "title": str(row['title']),
                "genres": genres,
                "keywords": keywords,
                "cast": cast_list,
                "crew": crew_list
            })
            if len(batch) >= 200:
                session.run(movie_cypher, batch=batch)
                batch = []
        if batch:
            session.run(movie_cypher, batch=batch)

    # NOTE: Review seeding removed in Phase 5.2.
    # Reviews are now seeded by mongodb_seed.py and linked to the graph
    # by neo4j_review_linker.py using the mongo_id bridge pattern.

    print("Seeding sample social graph ([:FRIENDS_WITH])...")
    sample_friends_cypher = """
    MATCH (u1:User), (u2:User)
    WHERE u1.id < u2.id AND rand() < 0.03
    MERGE (u1)-[:FRIENDS_WITH]->(u2)
    MERGE (u2)-[:FRIENDS_WITH]->(u1)
    """
    with driver.session(database="moviedb") as session:
        try:
            session.run(sample_friends_cypher)
            print("Sample FRIENDS_WITH edges seeded (requires existing users).")
        except Exception as e:
            print(f"Skipping FRIENDS_WITH seeding: {e}")

    print("Neo4j seeded with catalog + sample social graph!")
    driver.close()


if __name__ == "__main__":
    seed_neo4j()
