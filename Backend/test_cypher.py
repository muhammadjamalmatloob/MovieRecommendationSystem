import asyncio
from neo4j import GraphDatabase
from database.neo4j_database import driver

CYPHER_TEST = """
WITH $user_id AS uid
OPTIONAL MATCH (u:User {id: uid})

CALL {
    WITH u
    OPTIONAL MATCH (global_m:Movie)
    WHERE global_m IS NOT NULL 
      AND (u IS NULL OR NOT (u)-[:RATED]->(global_m)) 
      AND coalesce(global_m.avg_rating, 0) >= 4.0
    WITH global_m
    WHERE global_m IS NOT NULL
    ORDER BY global_m.ratings_count DESC, global_m.avg_rating DESC
    LIMIT 20
    RETURN collect({movie_id: global_m.id, title: global_m.title, score: 0}) AS global_recs
}
RETURN global_recs
"""

async def run():
    session = driver.session(database="moviedb")
    try:
        res = session.run(CYPHER_TEST, user_id=99999).data()
        print("RESULT LENGTH:", len(res))
        if res:
            print("RECS:", len(res[0].get("global_recs", [])))
    except Exception as e:
        import traceback
        traceback.print_exc()
    finally:
        session.close()

if __name__ == "__main__":
    asyncio.run(run())
