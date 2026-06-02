from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base
from pathlib import Path

import os
from dotenv import load_dotenv

script_dir = Path(__file__).resolve().parent
base_dir = script_dir.parent  
env_path = base_dir / '.env'
load_dotenv(dotenv_path=env_path)

URL_DATABASE = os.getenv("DATABASE_URL")

engine = create_engine(URL_DATABASE)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()
