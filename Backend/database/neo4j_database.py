import os
from pathlib import Path
from dotenv import load_dotenv
from neo4j import GraphDatabase


script_dir = Path(__file__).resolve().parent
base_dir = script_dir.parent  
env_path = base_dir / '.env'
load_dotenv(dotenv_path=env_path)

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")

if not NEO4J_PASSWORD:
    raise ValueError("Critical Configuration Error: 'NEO4J_PASSWORD' environment variable is missing!")


driver = GraphDatabase.driver(
    NEO4J_URI,
    auth=(NEO4J_USER, NEO4J_PASSWORD),       
)

def get_neo4j_session():
    
    session = driver.session(database="moviedb")
    try:
        yield session
    finally:
        session.close()