import os
import pandas as pd
from pymongo import MongoClient
from dotenv import load_dotenv
from pathlib import Path

script_dir = Path(__file__).resolve().parent
base_dir = script_dir.parent
env_path = base_dir / '.env'

load_dotenv(dotenv_path=env_path)

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "movie_db")

REVIEWS_CSV = os.getenv("REVIEWS_CSV")


def seed_mongodb():
    if not REVIEWS_CSV or not os.path.exists(REVIEWS_CSV):
        print(f"Missing file: {REVIEWS_CSV}")
        return

    print(f"Connecting to MongoDB at {MONGO_URI}...")
    client = MongoClient(MONGO_URI)
    db = client[MONGO_DB_NAME]
    reviews_coll = db["reviews"]

    print("Clearing existing reviews collection...")
    reviews_coll.delete_many({})

    print(f"Loading reviews from {REVIEWS_CSV}...")
    df = pd.read_csv(REVIEWS_CSV)
    df.columns = [c.strip() for c in df.columns]

    if 'review' in df.columns and 'review_text' not in df.columns:
        df = df.rename(columns={'review': 'review_text'})

    df['sentiment_result'] = pd.to_numeric(df['sentiment_result'], errors='coerce')
    df['movieId'] = pd.to_numeric(df['movieId'], errors='coerce')
    df['userId'] = pd.to_numeric(df['userId'], errors='coerce')
    df = df.dropna(subset=['userId', 'movieId', 'sentiment_result', 'review_text'])

    print("Inserting reviews into MongoDB (with userId/movieId for direct lookup)...")
    documents = []
    for _, row in df.iterrows():
        documents.append({
            "user_id": int(row['userId']),
            "movie_id": int(row['movieId']),
            "review_text": str(row['review_text']),
            "sentiment_result": int(row['sentiment_result']),
            "likes_count": 0
        })

    if documents:
        result = reviews_coll.insert_many(documents, ordered=False)
        print(f"Inserted {len(result.inserted_ids)} review documents.")

        mapping_file = base_dir / "scripts" / "review_mongo_id_mapping.csv"
        with open(mapping_file, "w") as f:
            f.write("userId,movieId,mongo_id,sentiment\n")
            for idx, (_, row) in enumerate(df.iterrows()):
                mongo_id = str(result.inserted_ids[idx])
                f.write(f"{int(row['userId'])},{int(row['movieId'])},{mongo_id},{int(row['sentiment_result'])}\n")
        print(f"Mapping written to {mapping_file}")
    else:
        print("No reviews to insert.")

    # Drop old indexes if they exist (ignore errors)
    try:
        reviews_coll.drop_index("sentiment_result_1")
    except Exception:
        pass
    try:
        reviews_coll.drop_index("likes_count_1")
    except Exception:
        pass

    # Create optimized indexes for direct lookup pattern
    reviews_coll.create_index("movie_id")
    reviews_coll.create_index("user_id")
    reviews_coll.create_index([("movie_id", 1), ("sentiment_result", 1)])

    client.close()
    print("MongoDB seeded successfully!")


if __name__ == "__main__":
    seed_mongodb()
