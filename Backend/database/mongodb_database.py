import os
from pathlib import Path
from pymongo import MongoClient


MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
DB_NAME = os.getenv("MONGO_DB_NAME", "movie_db")


client = MongoClient(MONGO_URI)


mongo_db = client[DB_NAME]

def get_mongo_reviews():
    try:
        yield mongo_db["reviews"]
    finally:
        pass