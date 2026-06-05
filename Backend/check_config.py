import sys
sys.path.insert(0, ".")
from dotenv import load_dotenv
load_dotenv(".env")
from core.config import settings
print("URL_DATABASE:", settings.URL_DATABASE)
print("MONGO_DB_NAME:", settings.MONGO_DB_NAME)
