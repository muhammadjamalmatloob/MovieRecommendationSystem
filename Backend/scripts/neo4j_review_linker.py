import os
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

MAPPING_CSV = base_dir / "scripts" / "review_mongo_id_mapping.csv"

USERS_CSV = os.getenv("USERS_CSV", str(base_dir.parent.parent / "dataset" / "users_record.csv"))


def link_reviews_to_neo4j():
    if not MAPPING_CSV.exists():
        print(f"Missing mapping file: {MAPPING_CSV}. Run mongodb_seed.py first.")
        return

    print("Loading user-movie-mongo_id mapping...")
    df = pd.read_csv(MAPPING_CSV)

    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))

    print("Creating (:Review) nodes and [:WROTE] / [:ABOUT_MOVIE] edges...")
    review_cypher = """
    UNWIND $batch AS r
    MERGE (u:User {id: r.userId})
    MERGE (m:Movie {id: r.movieId})
    MERGE (rev:Review {mongo_id: r.mongo_id})
    SET rev.sentiment = r.sentiment
    MERGE (rev)-[:ABOUT_MOVIE]->(m)
    MERGE (u)-[:WROTE]->(rev)
    """

    batch = []
    with driver.session(database="moviedb") as session:
        for _, row in df.iterrows():
            sentiment_str = "Positive" if int(row.get('sentiment', 1)) == 1 else "Negative"
            batch.append({
                "userId": int(row['userId']),
                "movieId": int(row['movieId']),
                "mongo_id": str(row['mongo_id']),
                "sentiment": sentiment_str
            })
            if len(batch) >= 500:
                session.run(review_cypher, batch=batch)
                batch = []
        if batch:
            session.run(review_cypher, batch=batch)

    print("Review graph links created!")
    driver.close()


if __name__ == "__main__":
    link_reviews_to_neo4j()
