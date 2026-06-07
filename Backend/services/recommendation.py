import asyncio
from typing import List, Dict, Optional
from neo4j import Session as Neo4jSession

from database.pgsql_database import SessionLocal
from models.pgsql_models import Movies, Users, Genres, MovieGenres

CYPHER_FRIEND_RECOMMENDATIONS = """
MATCH (u:User {id: $user_id})

// 1. Find potential friends (2-steps away via mutual friends)
OPTIONAL MATCH (u)-[:FRIENDS_WITH]-(mutual:User)-[:FRIENDS_WITH]-(candidate:User)
WHERE candidate <> u AND NOT (u)-[:FRIENDS_WITH]-(candidate)
WITH u, candidate, 
     COUNT(DISTINCT mutual) AS mutual_count, 
     COLLECT(DISTINCT {id: mutual.id, username: mutual.username}) AS mutual_friends_list

// 2. Fallback/Expand to other active users on the platform to prevent empty states
MATCH (all_candidates:User)
WHERE all_candidates <> u AND NOT (u)-[:FRIENDS_WITH]-(all_candidates)

// Bind candidate profiles together dynamically
WITH u, 
     COALESCE(candidate, all_candidates) AS target_user, 
     COALESCE(mutual_count, 0) AS mutuals,
     COALESCE(mutual_friends_list, []) AS mutual_friends
     
// 3. Calculate Global Centrality Metrics for the target pool based on schema definitions
OPTIONAL MATCH (target_user)-[:FRIENDS_WITH]-(f:User)
WITH u, target_user, mutuals, mutual_friends, COUNT(DISTINCT f) AS global_friend_count

OPTIONAL MATCH (target_user)<-[:ABOUT_MOVIE]-(rev:Review)
WITH u, target_user, mutuals, mutual_friends, global_friend_count, COUNT(DISTINCT rev) AS total_reviews

// 4. Heuristic Scoring Function
WITH target_user, mutual_friends,
     (mutuals * 10.0) + (global_friend_count * 1.0) + (total_reviews * 1.0) AS social_score
     
RETURN DISTINCT target_user.id AS user_id, 
                social_score AS score, 
                mutual_friends
ORDER BY score DESC
LIMIT $limit
"""

CYPHER_FOR_YOU = """
// Strategy 1: User-Based Collaborative Filtering (Primary)
OPTIONAL MATCH (u:User {id: $user_id})-[my_r:RATED]->(m:Movie)
WHERE my_r.stars >= 4
OPTIONAL MATCH (similar_user:User)-[sim_r:RATED]->(m)
WHERE sim_r.stars >= 4 AND similar_user <> u AND u IS NOT NULL

WITH u, similar_user, COUNT(m) AS similarity_score
WHERE similar_user IS NOT NULL
ORDER BY similarity_score DESC
LIMIT 10

OPTIONAL MATCH (similar_user)-[rec_r:RATED]->(rec:Movie)
WHERE rec_r.stars >= 4 AND NOT (u)-[:RATED]->(rec) AND rec IS NOT NULL

WITH u, rec, SUM(similarity_score) AS score
WHERE rec IS NOT NULL
WITH u, collect({movie_id: rec.id, title: rec.title, score: score}) AS primary_recs, count(rec) as primary_count

// Strategy 2: Global Fallback (Highly Rated/Trending Movies across the entire platform)
OPTIONAL MATCH (global_m:Movie)
WHERE NOT (u)-[:RATED]->(global_m)
OPTIONAL MATCH (:User)-[all_r:RATED]->(global_m)
WITH u, primary_recs, primary_count, global_m, AVG(all_r.stars) AS avg_rating, COUNT(all_r) AS review_count
WHERE avg_rating >= 4.0 OR (global_m.avg_rating >= 4.0) // Fallback checking node property if graph edges are light

ORDER BY review_count DESC, avg_rating DESC
LIMIT case when $limit > 20 then $limit else 20 end

WITH primary_recs, collect({movie_id: global_m.id, title: global_m.title, score: 0}) AS global_recs

// Combine both arrays (Collaborative Filtering first, then fill rest with Global Trending)
WITH primary_recs + global_recs AS all_recs
UNWIND all_recs AS r
WITH r WHERE r.movie_id IS NOT NULL

RETURN DISTINCT r.movie_id AS movie_id, r.title AS title, MAX(r.score) AS score
ORDER BY score DESC, movie_id ASC
LIMIT case when $limit > 20 then $limit else 20 end
"""

CYPHER_FRIENDS_FEED = """
// 1. Calculate number of unique friends
MATCH (u:User {id: $user_id})
OPTIONAL MATCH (u)-[:FRIENDS_WITH]-(f:User)
WITH u, COUNT(DISTINCT f) AS friend_count

// 2. Fetch recommendations from friends if any exist
OPTIONAL MATCH (u)-[:FRIENDS_WITH]-(friend:User)-[w:WANT_TO_WATCH]->(m_friend:Movie)
WHERE NOT (u)-[:WANT_TO_WATCH]->(m_friend) AND NOT (u)-[:RATED]->(m_friend)
WITH u, friend_count, 
     COLLECT(DISTINCT {
         movie_id: m_friend.id, 
         title: m_friend.title, 
         friend_username: friend.username, 
         friend_id: friend.id, 
         score: 5.0
     }) AS friend_recs
     
// 3. Fetch global trending items (Recent volume * high rating ratio) as backup pool
OPTIONAL MATCH (u2:User)-[r:RATED]->(m_trend:Movie)
WHERE r.timestamp IS NOT NULL AND datetime(r.timestamp) > datetime() - duration({days: 30})
  AND NOT (u)-[:WANT_TO_WATCH]->(m_trend) AND NOT (u)-[:RATED]->(m_trend)
WITH u, friend_count, friend_recs, m_trend, COUNT(r) AS total_watches, AVG(r.stars) AS avg_stars
WITH u, friend_count, friend_recs, m_trend, (total_watches * avg_stars) AS trend_weight, avg_stars, total_watches
ORDER BY trend_weight DESC
LIMIT $limit

WITH friend_count, friend_recs, 
     COLLECT({
         movie_id: m_trend.id, 
         title: m_trend.title, 
         friend_username: null, 
         friend_id: null, 
         score: trend_weight
     }) AS trending_recs

// 4. Evaluate Strategy based on friend thresholds (Structural logic block applied)
WITH friend_count, friend_recs, trending_recs,
     CASE 
       WHEN friend_count = 0 THEN trending_recs
       WHEN friend_count < 5 THEN friend_recs[0..5] + trending_recs[0..($limit - SIZE(friend_recs[0..5]))]
       ELSE friend_recs
     END AS final_pool

// 5. Unwind, deduplicate, and sort outputs cleanly
UNWIND final_pool AS rec
WITH rec WHERE rec.movie_id IS NOT NULL
RETURN DISTINCT rec.movie_id AS movie_id, 
                rec.title AS title, 
                MAX(rec.score) AS score, 
                rec.friend_username AS friend_username, 
                rec.friend_id AS friend_id
ORDER BY score DESC
LIMIT $limit
"""

CYPHER_SIMILAR_TO_THIS = """
// 1. Anchor the recommendation on the SPECIFIC movie the user is currently
//    viewing. Features of THIS movie (genres, keywords, actors, director)
//    become the input set for Jaccard similarity. Using $movie_id here is
//    what makes the recommendations differ per movie page.
//
//    The previous implementation used the user's full rating history
//    instead, which produced the SAME recommendations for every movie
//    page because the input feature set was constant per user.
MATCH (m_watched:Movie {id: $movie_id})
MATCH (m_watched)-[:HAS_GENRE|HAS_KEYWORD|ACTED_IN|DIRECTED]-(feature)
WITH m_watched,
     COLLECT(DISTINCT id(feature)) AS input_features,
     COUNT(DISTINCT feature)       AS input_feature_count

// 2. Optionally exclude movies the user has already rated. The OPTIONAL
//    MATCH + WHERE pattern handles the case where the user has no
//    RATED relationships (e.g. new user) without an explicit null check.
OPTIONAL MATCH (u:User {id: $user_id})-[ur:RATED]->(m_already)
WITH m_watched, input_features, input_feature_count, COLLECT(id(m_already)) AS user_watched_node_ids

// 3. Find candidate movies that share at least one feature with the anchor
MATCH (feature2)-[:HAS_GENRE|HAS_KEYWORD|ACTED_IN|DIRECTED]-(m2:Movie)
WHERE feature2 IS NOT NULL
  AND id(m2) <> id(m_watched)              // don't recommend the anchor itself
  AND (size(user_watched_node_ids) = 0 OR NOT id(m2) IN user_watched_node_ids)
WITH m2, input_features, input_feature_count,
     COLLECT(DISTINCT id(feature2)) AS m2_features,
     COUNT(DISTINCT feature2)       AS m2_feature_count

// 4. Jaccard similarity: |A ∩ B| / |A ∪ B|
WITH m2, m2_features, m2_feature_count, input_features, input_feature_count,
     [x IN m2_features WHERE x IN input_features] AS intersection
WITH m2, SIZE(intersection) AS intersection_count,
     (input_feature_count + m2_feature_count - SIZE(intersection)) AS union_count

WITH m2, toFloat(intersection_count) / union_count AS jaccard_index
WHERE jaccard_index > 0

RETURN m2.id AS movie_id, m2.title AS title, jaccard_index AS score
ORDER BY score DESC
LIMIT $limit
"""

CYPHER_TRENDING = """
MATCH (m:Movie)
OPTIONAL MATCH (u:User)-[r:RATED]->(m)
WHERE r.timestamp IS NOT NULL
  AND datetime(r.timestamp) > datetime() - duration({days: 30})
WITH m, 
     COUNT(r) AS recent_ratings, 
     COALESCE(AVG(r.stars), 0) AS avg_stars

// Calculate a trending score, falling back to a fraction of the movie's global metrics if recent activity is 0
WITH m, recent_ratings, avg_stars,
     CASE 
       WHEN recent_ratings > 0 THEN (recent_ratings * avg_stars)
       ELSE COALESCE(m.avg_rating, 0) * 0.1 + COALESCE(m.ratings_count, 0) * 0.01
     END AS trending_score

RETURN m.id AS movie_id, 
       m.title AS title, 
       recent_ratings, 
       avg_stars
ORDER BY trending_score DESC, avg_stars DESC, m.id ASC
LIMIT $limit
"""


CYPHER_BECAUSE_YOU_WATCHED = """
// 1. Get all base movies the user has already rated highly (surrogate for history)
MATCH (u:User {id: $user_id})-[r:RATED]->(m_watched:Movie)
WHERE r.stars >= 4
WITH u, COLLECT(id(m_watched)) AS watched_node_ids

// 2. Extract shared features from those watched movies
MATCH (m_watched_node)-[:HAS_GENRE|HAS_KEYWORD|ACTED_IN|DIRECTED]-(feature)
WHERE id(m_watched_node) IN watched_node_ids
WITH u, watched_node_ids, COUNT(DISTINCT feature) AS input_feature_count, COLLECT(DISTINCT id(feature)) AS input_features

// 3. Traverse through features to discover candidate target movies (Structural relationship fixed)
MATCH (feature)--(m2:Movie)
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

RETURN m2.id AS movie_id, m2.title AS title, jaccard_index AS score
ORDER BY score DESC
LIMIT $limit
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
            _exec_neo4j_sync, neo4j_db, CYPHER_SIMILAR_TO_THIS,
            user_id=user_id, movie_id=movie_id, limit=limit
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
        # Single bulk query to fetch genres for all candidate movies.
        # movie_genres.movie_id is indexed; this stays sub-millisecond for ~40 rows.
        genre_rows = (
            db.query(MovieGenres.movie_id, Genres.name)
            .join(Genres, Genres.id == MovieGenres.genre_id)
            .filter(MovieGenres.movie_id.in_(movie_ids))
            .all()
        )
    finally:
        db.close()

    genres_map: Dict[int, List[str]] = {}
    for mid, gname in genre_rows:
        genres_map.setdefault(mid, []).append(gname)

    movie_map = {m.id: _serialize_movie(m, genres_map) for m in rows}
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


def _serialize_movie(m: Movies, genres_map: Optional[Dict[int, List[str]]] = None) -> dict:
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
        "genres": (genres_map or {}).get(m.id, []),
    }


async def hydrate_movies(raw_results: List[dict]) -> List[dict]:
    return await asyncio.to_thread(_hydrate_movies_sync, raw_results)

async def get_friend_recommendations(user_id: int, neo4j_db: Neo4jSession, limit: int = 20) -> List[dict]:
    if limit <= 0:
        return []
    try:
        return await asyncio.to_thread(
            _exec_neo4j_sync, neo4j_db, CYPHER_FRIEND_RECOMMENDATIONS, user_id=user_id, limit=limit
        )
    except Exception as e:
        print(f"[recommendation] get_friend_recommendations failed: {e}")
        return []


def _serialize_user(u: Users) -> dict:
    return {
        "id": u.id,
        "first_name": u.first_name,
        "second_name": u.second_name,
        "username": u.username,
        "email": u.email,
        "friends": u.friends,
        "profile": u.profile,
        "created_at": u.created_at.isoformat() if u.created_at else None,
    }

def _hydrate_users_sync(raw_results: List[dict]) -> List[dict]:
    if not raw_results:
        return []
    user_ids = [r.get("user_id") for r in raw_results if r.get("user_id") is not None]
    if not user_ids:
        return []
        
    db = SessionLocal()
    try:
        rows = db.query(Users).filter(Users.id.in_(user_ids)).all()
    finally:
        db.close()

    user_map = {u.id: _serialize_user(u) for u in rows}
    hydrated = []
    
    for raw in raw_results:
        uid = raw.get("user_id")
        user_profile = user_map.get(uid)
        if not user_profile:
            continue
            
        mutuals = raw.get("mutual_friends", [])
        
        entry = {
            "user": user_profile,
            "score": float(raw["score"]) if raw.get("score") is not None else 0.0,
            "mutual_friends": mutuals  
        }
        hydrated.append(entry)
    return hydrated

async def hydrate_users(raw_results: List[dict]) -> List[dict]:
    return await asyncio.to_thread(_hydrate_users_sync, raw_results)