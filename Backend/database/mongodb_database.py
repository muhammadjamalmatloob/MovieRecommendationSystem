from pymongo import MongoClient

from core.config import settings

client = MongoClient(settings.MONGO_URI)

mongo_db = client[settings.MONGO_DB_NAME]

def get_mongo_reviews():
    try:
        yield mongo_db["reviews"]
    finally:
        pass