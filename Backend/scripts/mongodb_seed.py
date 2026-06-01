import os
import pandas as pd
from pymongo import MongoClient

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
DB_NAME = "movie_db"
COLLECTION_NAME = "reviews"
# Replace this link with your own where you have placed the dataset I sent in whatsapp group(Dataset.zip)

CSV_PATH = "D:/CS/4thsem/Material/AI_ADMS_Project/DataSet/reviews_with_metadata.csv"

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
    
    # **CRITICAL FIX**: Coerce all numeric columns from string to int
    # CSV reads everything as string; explicit conversion prevents type errors
    df['review_id'] = pd.to_numeric(df['review_id'], errors='coerce')
    df['userId'] = pd.to_numeric(df['userId'], errors='coerce')
    df['movieId'] = pd.to_numeric(df['movieId'], errors='coerce')
    df['sentiment_result'] = pd.to_numeric(df['sentiment_result'], errors='coerce')
    df['likes_count'] = pd.to_numeric(df['likes_count'], errors='coerce')
    
    # Drop corrupted rows where critical fields couldn't convert to numeric
    df = df.dropna(subset=['review_id', 'userId', 'movieId', 'sentiment_result', 'likes_count'])
    
    print(f"Data validation: {len(df)} valid records out of original dataset")

    records = []
    for _, row in df.iterrows():
        records.append({
            "review_id": int(row["review_id"]),
            "userId": int(row["userId"]),
            "movieId": int(row["movieId"]),
            "review_text": str(row["review"]),
            "sentiment_result": int(row["sentiment_result"]),  # 0: Negative, 1: Positive
            "likes_count": int(row["likes_count"])
        })

    if records:
        collection.delete_many({})
        collection.insert_many(records)
        print(f"Successfully seeded {len(records)} raw reviews into MongoDB.")
    
    client.close()

if __name__ == "__main__":
    seed_mongodb()