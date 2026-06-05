import os
import redis
from dotenv import load_dotenv

load_dotenv()

REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
REDIS_DB = int(os.getenv("REDIS_DB", 0))

_redis_client = None
_redis_failed = False

def get_redis_client():
    global _redis_client, _redis_failed
    if _redis_failed:
        return None
    if _redis_client is None:
        try:
            _redis_client = redis.Redis(
                host=REDIS_HOST,
                port=REDIS_PORT,
                db=REDIS_DB,
                decode_responses=True,
                socket_connect_timeout=0.5,
                socket_timeout=0.5
            )
            _redis_client.ping()
        except Exception as e:
            print(f"[Redis Warning] Connection failed: {e}. Falling back to PostgreSQL-only.")
            _redis_client = None
            _redis_failed = True
    return _redis_client
