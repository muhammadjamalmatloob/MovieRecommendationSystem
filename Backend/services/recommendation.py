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



'''
async def get_for_you_feed(user_id: int, neo4j_driver, limit: int = 20) -> List[dict]:
    """
    User-Based Collaborative Filtering.
    Finds 'look-alike' users who watched (reviewed) and liked the same movies, 
    then recommends highly approved movies watched by those neighbors that the target user hasn't seen.
    """
    query = """
    MATCH (u:User {id: $user_id})-[:WROTE]->(r1:Review {sentiment: 'Positive'})-[:ABOUT_MOVIE]->(m:Movie)
    MATCH (similar_user:User)-[:WROTE]->(r2:Review {sentiment: 'Positive'})-[:ABOUT_MOVIE]->(m)
    WHERE similar_user <> u
    
    WITH similar_user, COUNT(m) AS similarity_score, u
    ORDER BY similarity_score DESC
    LIMIT 10
    
    MATCH (similar_user)-[:WROTE]->(r3:Review {sentiment: 'Positive'})-[:ABOUT_MOVIE]->(rec:Movie)
    WHERE NOT (u)-[:WROTE]->()-[:ABOUT_MOVIE]->(rec)
    
    RETURN rec.id AS id, rec.title AS title, SUM(similarity_score) AS recommendation_score
    ORDER BY recommendation_score DESC
    LIMIT $limit
    """
    with neo4j_driver.session(database="moviedb") as session:
        result = session.run(query, user_id=user_id, limit=limit)
        return [{"id": record["id"], "title": record["title"], "score": record["recommendation_score"]} for record in result]


async def get_friends_feed(user_id: int, neo4j_driver, limit: int = 20) -> List[dict]:
    """
    Social-Based Hybrid Recommendation with Trending Fallback.
    Checks friend count first:
    - If friends < 5: Combines friends' positive movies and global trending movies.
    - If friends == 0: Recommends pure global trending movies.
    Filters out items the user has already reviewed.
    """
    query = """
    // 1. Calculate number of unique friends
    MATCH (u:User {id: $user_id})
    OPTIONAL MATCH (u)-[:FRIENDS_WITH]-(f:User)
    WITH u, COUNT(DISTINCT f) AS friend_count
    
    // 2. Fetch recommendations from friends if any exist
    OPTIONAL MATCH (u)-[:FRIENDS_WITH]-(friend:User)-[:WROTE]->(r:Review {sentiment: 'Positive'})-[:ABOUT_MOVIE]->(m_friend:Movie)
    WHERE NOT (u)-[:WROTE]->()-[:ABOUT_MOVIE]->(m_friend)
    WITH u, friend_count, 
         COLLECT(DISTINCT {id: m_friend.id, title: m_friend.title, score: 5.0}) AS friend_recs
         
    // 3. Fetch global trending items (Volume * Positive ratio) as backup pool
    OPTIONAL MATCH (m_trend:Movie)<-[:ABOUT_MOVIE]-(rev:Review)
    WHERE NOT (u)-[:WROTE]->()-[:ABOUT_MOVIE]->(m_trend)
    WITH u, friend_count, friend_recs, m_trend, COUNT(rev) AS total_watches,
         SUM(CASE WHEN rev.sentiment = 'Positive' THEN 1 ELSE 0 END) AS positive_watches
    WITH u, friend_count, friend_recs, m_trend, (total_watches * (toFloat(positive_watches) / total_watches)) AS trend_weight
    ORDER BY trend_weight DESC
    LIMIT $limit
    
    WITH friend_count, friend_recs, 
         COLLECT({id: m_trend.id, title: m_trend.title, score: trend_weight}) AS trending_recs
         
    // 4. Evaluate Strategy based on friend thresholds
    WITH CASE 
      WHEN friend_count == 0 THEN trending_recs
      WHEN friend_count < 5 THEN friend_recs[0..5] + trending_recs[0..($limit - SIZE(friend_recs[0..5]))]
      ELSE friend_recs
    END AS final_pool
    
    // 5. Unwind, deduplicate, and sort outputs cleanly
    UNWIND final_pool AS rec
    WITH rec WHERE rec.id IS NOT NULL
    RETURN DISTINCT rec.id AS id, rec.title AS title, MAX(rec.score) AS combined_score
    ORDER BY combined_score DESC
    LIMIT $limit
    """
    with neo4j_driver.session(database="moviedb") as session:
        result = session.run(query, user_id=user_id, limit=limit)
        return [{"id": record["id"], "title": record["title"]} for record in result]


async def get_because_you_watched(user_id: int, neo4j_driver, limit: int = 10) -> List[dict]:
    """
    Content-Based Filtering using Jaccard Similarity over User's Entire History.
    Finds movies the user watched/rated via [:WROTE]->(:Review)-[:ABOUT_MOVIE],
    extracts metadata attributes, and finds similar movies the user hasn't seen.
    """
    query = """
    // 1. Get all base movies the user has already rated/watched
    MATCH (u:User {id: $user_id})-[:WROTE]->(:Review)-[:ABOUT_MOVIE]->(m_watched:Movie)
    WITH u, COLLECT(id(m_watched)) AS watched_node_ids
    
    // 2. Extract shared features from those watched movies
    MATCH (m_watched_node)-[:HAS_GENRE|HAS_KEYWORD|ACTED_IN|DIRECTED]-(feature)
    WHERE id(m_watched_node) IN watched_node_ids
    WITH u, watched_node_ids, COUNT(DISTINCT feature) AS input_feature_count, COLLECT(DISTINCT id(feature)) AS input_features
    
    // 3. Traverse through features to discover candidate target movies 
    MATCH (feature)-(m2:Movie)
    WHERE NOT id(m2) IN watched_node_ids  // Eliminate already watched movies
    
    // 4. Calculate total features for comparison pools
    MATCH (m2)-[:HAS_GENRE|HAS_KEYWORD|ACTED_IN|DIRECTED]-(f2)
    WITH input_features, input_feature_count, m2, COUNT(DISTINCT f2) AS m2_feature_count, COLLECT(DISTINCT id(f2)) AS m2_features
    
    // 5. Compute Jaccard Intersection over Union
    WITH m2, [x IN input_features WHERE x IN m2_features] AS intersection, input_feature_count, m2_feature_count
    WITH m2, SIZE(intersection) AS intersection_count,
         (input_feature_count + m2_feature_count - SIZE(intersection)) AS union_count
         
    WITH m2, toFloat(intersection_count) / union_count AS jaccard_index
    WHERE jaccard_index > 0
    
    RETURN m2.id AS id, m2.title AS title, jaccard_index
    ORDER BY jaccard_index DESC
    LIMIT $limit
    """
    with neo4j_driver.session(database="moviedb") as session:
        result = session.run(query, user_id=user_id, limit=limit)
        return [{"id": record["id"], "title": record["title"], "similarity": round(record["jaccard_index"], 4)} for record in result]


async def get_trending(neo4j_driver, limit: int = 20) -> List[dict]:
    """
    Global Popularity & Engagement Density.
    Ranks items by watch volume weighted heavily by positive sentiment ratios.
    """
    query = """
    MATCH (m:Movie)<-[r:ABOUT_MOVIE]-(rev:Review)
    WITH m, COUNT(rev) AS total_watches,
         SUM(CASE WHEN rev.sentiment = 'Positive' THEN 1 ELSE 0 END) AS positive_watches
    
    WITH m, total_watches, positive_watches,
         (toFloat(positive_watches) / total_watches) AS positive_ratio
         
    WITH m, (total_watches * positive_ratio) AS trending_score
    RETURN m.id AS id, m.title AS title, trending_score
    ORDER BY trending_score DESC
    LIMIT $limit
    """
    with neo4j_driver.session(database="moviedb") as session:
        result = session.run(query, limit=limit)
        return [{"id": record["id"], "title": record["title"], "trending_score": round(record["trending_score"], 2)} for record in result]
  
    
async def get_friend_recommendations(user_id: int, neo4j_driver, limit: int = 20) -> List[dict]:
    """
    Social Discovery Engine (People You May Know).
    Scores potential friends using:
    - Shared mutual friends (Weight: 10x per friend)
    - Global popularity (Count of their direct friends)
    - Activity density (Count of reviews they have written)
    """
    query = """
    MATCH (u:User {id: $user_id})
    
    // 1. Find potential friends (2-steps away via mutual friends)
    OPTIONAL MATCH (u)-[:FRIENDS_WITH]-(mutual)-[:FRIENDS_WITH]-(candidate:User)
    WHERE candidate <> u AND NOT (u)-[:FRIENDS_WITH]-(candidate)
    WITH u, candidate, COUNT(DISTINCT mutual) AS mutual_count
    
    // 2. Fallback/Expand to other active or popular users on the platform
    // This catches users even if there are no mutual connections
    MATCH (all_candidates:User)
    WHERE all_candidates <> u AND NOT (u)-[:FRIENDS_WITH]-(all_candidates)
    
    // Bind candidate profiles together dynamically
    WITH u, 
         COALESCE(candidate, all_candidates) AS target_user, 
         COALESCE(mutual_count, 0) AS mutuals
         
    // 3. Calculate Global Centrality Metrics for the target pool
    OPTIONAL MATCH (target_user)-[:FRIENDS_WITH]-(f:User)
    WITH u, target_user, mutuals, COUNT(DISTINCT f) AS global_friend_count
    
    OPTIONAL MATCH (target_user)-[:WROTE]->(rev:Review)
    WITH u, target_user, mutuals, global_friend_count, COUNT(DISTINCT rev) AS total_reviews
    
    // 4. Heuristic Scoring Function
    WITH target_user,
         (mutuals * 10.0) + (global_friend_count * 1.0) + (total_reviews * 1.0) AS social_score
         
    RETURN DISTINCT target_user.id AS id, social_score
    ORDER BY social_score DESC
    LIMIT $limit
    """
    with neo4j_driver.session(database="moviedb") as session:
        result = session.run(query, user_id=user_id, limit=limit)
        return [{"id": record["id"], "score": round(record["social_score"], 2)} for record in result]
'''