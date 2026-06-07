import os, sys
sys.path.insert(0, ".")
from dotenv import load_dotenv
load_dotenv(".env")

from neo4j import GraphDatabase

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "")

driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))

try:
    with driver.session(database="moviedb") as session:
        # count Users, Movies, Reviews
        res_u = session.run("MATCH (u:User) RETURN count(u) as c")
        users_count = res_u.single()["c"]
        res_m = session.run("MATCH (m:Movie) RETURN count(m) as c")
        movies_count = res_m.single()["c"]
        res_r = session.run("MATCH (r:Review) RETURN count(r) as c")
        reviews_count = res_r.single()["c"]
        res_rel = session.run("MATCH ()-[r:ABOUT_MOVIE]->() RETURN count(r) as c")
        about_count = res_rel.single()["c"]
        
        print(f"moviedb database stats:")
        print(f"  Users: {users_count}")
        print(f"  Movies: {movies_count}")
        print(f"  Reviews: {reviews_count}")
        print(f"  ABOUT_MOVIE relationships: {about_count}")
except Exception as e:
    print(f"Error checking stats: {e}")
finally:
    driver.close()
