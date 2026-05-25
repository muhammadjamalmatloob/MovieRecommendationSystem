import os
import pandas as pd
from pymongo import MongoClient

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
DB_NAME = "movie_db"
COLLECTION_NAME = "reviews"
# Replace this link with your own where you have placed the dataset I sent in whatsapp group(Dataset.zip)

CSV_PATH = "Dataset/reviews_with_metadata.csv"

def seed_mongodb():
    if not os.path.exists(CSV_PATH):
        print(f"Error: Could not find CSV file at {CSV_PATH}")
        return

    print("Connecting to MongoDB for seeding reviews...")
    client = MongoClient(MONGO_URI)
    db = client[DB_NAME]
    collection = db[COLLECTION_NAME]

    # Database index for fast searching 
    collection.create_index("movieId")
    collection.create_index("review_id", unique=True)

    print(f"Reading dataset from {CSV_PATH}...")
    df = pd.read_csv(CSV_PATH)
    df.columns = [col.strip() for col in df.columns]

    records = []
    for _, row in df.iterrows():
        records.append({
            "review_id": int(row["review_id"]),
            "userId": int(row["userId"]),
            "movieId": int(row["movieId"]),
            "review_text": str(row["review"]),
            "sentiment_result": int(row["sentiment_result"]), # 0: Negative, 1: Positive
            "likes_count": int(row["likes_count"])
        })

    if records:
        collection.delete_many({})
        collection.insert_many(records)
        print(f"Successfully seeded {len(records)} raw reviews into MongoDB.")
    
    client.close()

if __name__ == "__main__":
    seed_mongodb()