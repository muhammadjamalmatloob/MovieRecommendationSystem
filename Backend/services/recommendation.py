import asyncio
from typing import List, Dict, Optional
from neo4j import Session as Neo4jSession

from database.pgsql_database import SessionLocal
from models.pgsql_models import Movies


CYPHER_FOR_YOU = """
MATCH (me:User {id: $user_id})-[my_r:RATED]->(m1:Movie)
WHERE my_r.stars >= 4
MATCH (m1)-[:HAS_KEYWORD]->(k:Keyword)<-[:HAS_KEYWORD]-(m2:Movie)
WHERE m1 <> m2 AND NOT (me)-[:RATED]->(m2)
WITH m2, count(DISTINCT k) AS score
ORDER BY score DESC
LIMIT $limit
RETURN m2.id AS movie_id, m2.title AS title, score
"""

CYPHER_FRIENDS_FEED = """
MATCH (me:User {id: $user_id})-[:FRIENDS_WITH]->(friend:User)
MATCH (friend)-[w:WANT_TO_WATCH]->(m:Movie)
WHERE NOT (me)-[:WANT_TO_WATCH]->(m) AND NOT (me)-[:RATED]->(m)
WITH m, friend, w
ORDER BY w.added_at DESC
LIMIT $limit
RETURN m.id AS movie_id, m.title AS title, friend.username AS friend_username, friend.id AS friend_id
"""

CYPHER_BECAUSE_YOU_WATCHED = """
MATCH (m1:Movie {id: $movie_id})-[:HAS_KEYWORD]->(k:Keyword)
      <-[:HAS_KEYWORD]-(m2:Movie)
WHERE m1 <> m2
WITH m2, count(DISTINCT k) AS score
ORDER BY score DESC
LIMIT $limit
RETURN m2.id AS movie_id, m2.title AS title, score
"""

CYPHER_TRENDING = """
MATCH (u:User)-[r:RATED]->(m:Movie)
WHERE r.timestamp IS NOT NULL
  AND datetime(r.timestamp) > datetime() - duration({days: 30})
WITH m, count(r) AS recent_ratings, avg(r.stars) AS avg_stars
ORDER BY recent_ratings DESC, avg_stars DESC
LIMIT $limit
RETURN m.id AS movie_id, m.title AS title, recent_ratings, avg_stars
"""


def _exec_neo4j_sync(neo4j_db: Neo4jSession, cypher: str, **params) -> List[dict]:
    result = neo4j_db.run(cypher, **params)
    return [dict(record) for record in result]


async def get_for_you_feed(user_id: int, neo4j_db: Neo4jSession, limit: int = 20) -> List[dict]:
    if limit <= 0:
        return []
    try:
        return await asyncio.to_thread(
            _exec_neo4j_sync, neo4j_db, CYPHER_FOR_YOU, user_id=user_id, limit=limit
        )
    except Exception as e:
        print(f"[recommendation] get_for_you_feed failed: {e}")
        return []


async def get_friends_feed(user_id: int, neo4j_db: Neo4jSession, limit: int = 20) -> List[dict]:
    if limit <= 0:
        return []
    try:
        return await asyncio.to_thread(
            _exec_neo4j_sync, neo4j_db, CYPHER_FRIENDS_FEED, user_id=user_id, limit=limit
        )
    except Exception as e:
        print(f"[recommendation] get_friends_feed failed: {e}")
        return []


async def get_because_you_watched(user_id: int, movie_id: int, neo4j_db: Neo4jSession, limit: int = 10) -> List[dict]:
    if limit <= 0:
        return []
    try:
        return await asyncio.to_thread(
            _exec_neo4j_sync, neo4j_db, CYPHER_BECAUSE_YOU_WATCHED, movie_id=movie_id, limit=limit
        )
    except Exception as e:
        print(f"[recommendation] get_because_you_watched failed: {e}")
        return []


async def get_trending(neo4j_db: Neo4jSession, limit: int = 20) -> List[dict]:
    if limit <= 0:
        return []
    try:
        return await asyncio.to_thread(
            _exec_neo4j_sync, neo4j_db, CYPHER_TRENDING, limit=limit
        )
    except Exception as e:
        print(f"[recommendation] get_trending failed: {e}")
        return []


def _hydrate_movies_sync(raw_results: List[dict], extra_field: Optional[str] = None) -> List[dict]:
    if not raw_results:
        return []
    movie_ids = [r.get("movie_id") for r in raw_results if r.get("movie_id") is not None]
    if not movie_ids:
        return []
    db = SessionLocal()
    try:
        rows = db.query(Movies).filter(Movies.id.in_(movie_ids)).all()
    finally:
        db.close()

    movie_map = {m.id: _serialize_movie(m) for m in rows}
    hydrated = []
    for raw in raw_results:
        mid = raw.get("movie_id")
        movie = movie_map.get(mid)
        if not movie:
            continue
        entry = {"movie": movie}
        if "score" in raw:
            entry["score"] = raw["score"]
        if "recent_ratings" in raw:
            entry["recent_ratings"] = raw["recent_ratings"]
        if "avg_stars" in raw:
            entry["avg_stars"] = float(raw["avg_stars"]) if raw["avg_stars"] is not None else None
        if "friend_username" in raw:
            entry["friend_username"] = raw["friend_username"]
        if "friend_id" in raw:
            entry["friend_id"] = raw["friend_id"]
        hydrated.append(entry)
    return hydrated


def _serialize_movie(m: Movies) -> dict:
    return {
        "id": m.id,
        "imdb_id": m.imdb_id,
        "tmdb_id": m.tmdb_id,
        "title": m.title,
        "tagline": m.tagline,
        "overview": m.overview,
        "release_date": m.release_date.isoformat() if m.release_date else None,
        "runtime_minutes": m.runtime_minutes,
        "language": m.language,
        "review_count": m.review_count,
        "avg_rating": m.avg_rating,
        "ratings_count": m.ratings_count,
        "poster_url": m.poster_url,
        "trailer_url": m.trailer_url,
        "director": m.director,
        "writers": m.writers,
        "actors": m.actors,
        "studios": m.studios,
    }


async def hydrate_movies(raw_results: List[dict]) -> List[dict]:
    return await asyncio.to_thread(_hydrate_movies_sync, raw_results)
