from neo4j import GraphDatabase

from core.config import settings

if not settings.NEO4J_PASSWORD:
    raise ValueError("Critical Configuration Error: 'NEO4J_PASSWORD' environment variable is missing!")

driver = GraphDatabase.driver(
    settings.NEO4J_URI,
    auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
    connection_timeout=2.0,
    max_transaction_retry_time=1.0
)

def get_neo4j_session():
    session = driver.session(database="moviedb")
    try:
        yield session
    finally:
        session.close()