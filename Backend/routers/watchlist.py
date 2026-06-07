from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import Annotated, List
from sqlalchemy.orm import Session
from neo4j import Session as Neo4jSession
import asyncio

from routers.auth import get_current_user
from database.neo4j_database import get_neo4j_session
from database.pgsql_database import SessionLocal
from database.redis_cache import get_redis_client
from models.pgsql_models import Movies, UserWatchlists
from models.pgsql_schemas import MovieResponse

router = APIRouter(
    prefix="/users/me/watchlist",
    tags=["watchlist"]
)

neo4j_dependency = Annotated[Neo4jSession, Depends(get_neo4j_session)]
user_dependency = Annotated[dict, Depends(get_current_user)]

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

db_dependency = Annotated[Session, Depends(get_db)]

def _redis_watchlist_key(user_id: int) -> str:
    return f"user:{user_id}:watchlist"

def _sync_redis_watchlist_add(user_id: int, movie_id: int):
    r = get_redis_client()
    if r:
        try:
            r.sadd(_redis_watchlist_key(user_id), movie_id)
        except Exception as e:
            print(f"[Redis Warning] Failed to add to cache: {e}")

def _sync_redis_watchlist_remove(user_id: int, movie_id: int):
    r = get_redis_client()
    if r:
        try:
            r.srem(_redis_watchlist_key(user_id), movie_id)
        except Exception as e:
            print(f"[Redis Warning] Failed to remove from cache: {e}")

@router.get("/", response_model=List[MovieResponse])
async def get_watchlist(
    user: user_dependency,
    db: db_dependency
):
    watchlists = db.query(UserWatchlists).filter(UserWatchlists.user_id == user["id"]).all()
    if not watchlists:
        return []

    movie_ids = [w.movie_id for w in watchlists]
    movies = db.query(Movies).filter(Movies.id.in_(movie_ids)).all()
    return movies

@router.post("/", status_code=status.HTTP_201_CREATED)
async def add_to_watchlist(
    user: user_dependency,
    db: db_dependency,
    neo4j_db: neo4j_dependency,
    movie_id: int = Query(..., description="Movie ID to add")
):
    # Check if movie exists in PostgreSQL
    movie = db.query(Movies).filter(Movies.id == movie_id).first()
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found.")

    # Check if already in watchlist
    existing = db.query(UserWatchlists).filter(
        UserWatchlists.user_id == user["id"],
        UserWatchlists.movie_id == movie_id
    ).first()
    
    if existing:
        return {"status": "already_added", "movie_id": movie_id}

    # Primary: PostgreSQL
    new_watchlist = UserWatchlists(user_id=user["id"], movie_id=movie_id)
    db.add(new_watchlist)
    db.commit()

    # Mirror: Neo4j (best-effort — PostgreSQL is source of truth).
    # Use `await asyncio.to_thread(...)` (NOT fire-and-forget
    # `loop.run_in_executor(...)`) so the worker thread completes
    # before the request returns. Fire-and-forget leaves the Neo4j
    # driver socket open in the background; when the dependency's
    # `finally: session.close()` runs, it tries to drain the buffer
    # while the worker is still writing — producing the
    # `BufferError: Existing exports of data: object cannot be re-sized`
    # stack trace the user saw in the logs.
    try:
        await asyncio.to_thread(lambda: neo4j_db.run(
            """
            MATCH (u:User {id: $uid})
            MATCH (m:Movie {id: $mid})
            MERGE (u)-[w:WANT_TO_WATCH]->(m)
            ON CREATE SET w.added_at = timestamp()
            """,
            uid=user["id"],
            mid=movie_id
        ).consume())
    except Exception:
        pass

    # Cache: Redis write-through
    _sync_redis_watchlist_add(user["id"], movie_id)

    return {"status": "added", "movie_id": movie_id}

@router.delete("/{movie_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_from_watchlist(
    movie_id: int,
    user: user_dependency,
    db: db_dependency,
    neo4j_db: neo4j_dependency
):
    # Primary: PostgreSQL
    existing = db.query(UserWatchlists).filter(
        UserWatchlists.user_id == user["id"],
        UserWatchlists.movie_id == movie_id
    ).first()
    
    if not existing:
        raise HTTPException(status_code=404, detail="Movie not in watchlist.")
        
    db.delete(existing)
    db.commit()

    # Mirror: Neo4j (best-effort — PostgreSQL is source of truth).
    # See the comment in add_to_watchlist for why we use
    # `await asyncio.to_thread` instead of `loop.run_in_executor`.
    try:
        await asyncio.to_thread(lambda: neo4j_db.run(
            """
            MATCH (u:User {id: $uid})-[w:WANT_TO_WATCH]->(m:Movie {id: $mid})
            DELETE w
            """,
            uid=user["id"],
            mid=movie_id
        ).consume())
    except Exception:
        pass

    # Cache: Redis write-through remove
    _sync_redis_watchlist_remove(user["id"], movie_id)

    return None

@router.get("/check/{movie_id}")
async def is_in_watchlist(
    movie_id: int,
    user: user_dependency,
    db: db_dependency
):
    # O(1) lookup via Redis cache (fallback to PostgreSQL)
    r = get_redis_client()
    if r:
        try:
            is_member = r.sismember(_redis_watchlist_key(user["id"]), movie_id)
            return {"in_watchlist": bool(is_member)}
        except Exception as e:
            print(f"[Redis Warning] Cache lookup failed, falling back to PostgreSQL: {e}")

    # Fallback: O(log N) lookup in PostgreSQL
    existing = db.query(UserWatchlists).filter(
        UserWatchlists.user_id == user["id"],
        UserWatchlists.movie_id == movie_id
    ).first()
    
    return {"in_watchlist": existing is not None}
