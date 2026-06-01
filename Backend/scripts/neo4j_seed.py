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


MOVIES_CSV = "D:/CS/4thsem/Material/AI_ADMS_Project/DataSet/movies_metadata.csv"
CREDITS_CSV = "D:/CS/4thsem/Material/AI_ADMS_Project/DataSet/credits.csv"
KEYWORDS_CSV = "D:/CS/4thsem/Material/AI_ADMS_Project/DataSet/keywords.csv"
REVIEWS_CSV = "D:/CS/4thsem/Material/AI_ADMS_Project/DataSet/reviews_with_metadata.csv" 
REVIEW_LIKES_CSV = "D:/CS/4thsem/Material/AI_ADMS_Project/DataSet/review_likes_dummy.csv"

def safe_json_parse(val):
    if pd.isna(val) or not isinstance(val, str):
        return []
    try:
        return json.loads(val.replace("'", '"'))
    except:
        return []

def seed_neo4j():
    
    all_paths = [MOVIES_CSV, CREDITS_CSV, KEYWORDS_CSV, REVIEWS_CSV, REVIEW_LIKES_CSV]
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
        session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (r:Review) REQUIRE r.id IS UNIQUE")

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

    print("Processing User-Review Identity Network...")
    df_r = pd.read_csv(REVIEWS_CSV)
    df_r.columns = [c.strip() for c in df_r.columns]
    
    # **CRITICAL FIX**: Coerce sentiment_result to integer type (CSV reads as string)
    df_r['sentiment_result'] = pd.to_numeric(df_r['sentiment_result'], errors='coerce')
    df_r['movieId'] = pd.to_numeric(df_r['movieId'], errors='coerce')
    df_r['userId'] = pd.to_numeric(df_r['userId'], errors='coerce')
    df_r['review_id'] = pd.to_numeric(df_r['review_id'], errors='coerce')
    
    # Drop rows with any missing critical values
    df_r = df_r.dropna(subset=['userId', 'movieId', 'sentiment_result', 'review_id'])

    review_core_cypher = """
    UNWIND $batch AS r
    MERGE (u:User {id: r.userId})
    MERGE (m:Movie {id: r.movieId})
    
    MERGE (u)-[rate:RATED]->(m)
    SET rate.rating = r.stars
    
    MERGE (rev:Review {id: r.reviewId})
    SET rev.sentiment = r.sentiment
    MERGE (rev)-[:ABOUT_MOVIE]->(m)
    MERGE (u)-[:WROTE]->(rev)
    """

    batch = []
    with driver.session(database="moviedb") as session:
        for idx, row in df_r.iterrows():
            # sentiment_result now safely numeric (0 or 1)
            sentiment_val = int(row['sentiment_result']) if pd.notna(row['sentiment_result']) else 0
            sentiment_str = "Positive" if sentiment_val == 1 else "Negative"
            star_rating = 5 if sentiment_str == "Positive" else 1
            
            batch.append({
                "reviewId": int(row['review_id']),
                "userId": int(row['userId']),
                "movieId": int(row['movieId']),
                "sentiment": sentiment_str,
                "stars": star_rating
            })
            if len(batch) >= 500:
                session.run(review_core_cypher, batch=batch)
                batch = []
        if batch:
            session.run(review_core_cypher, batch=batch)

    print("Processing Social Endorsements (User-Review Likes)...")
    df_likes = pd.read_csv(REVIEW_LIKES_CSV)
    df_likes.columns = [c.strip() for c in df_likes.columns]
    df_likes = df_likes.dropna(subset=['user_id', 'review_id'])

    likes_cypher = """
    UNWIND $batch AS l
    MERGE (u:User {id: l.userId})
    WITH u, l
    MATCH (r:Review {id: l.reviewId})
    MERGE (u)-[:LIKED]->(r)
    """

    batch = []
    with driver.session(database="moviedb") as session:
        for _, row in df_likes.iterrows():
            batch.append({
                "userId": int(row['user_id']),
                "reviewId": int(row['review_id'])
            })
            if len(batch) >= 500:
                session.run(likes_cypher, batch=batch)
                batch = []
        if batch:
            session.run(likes_cypher, batch=batch)

    print("Neo4j Database fully constructed with highly optimized index structures!")
    driver.close()

if __name__ == "__main__":
    seed_neo4j()