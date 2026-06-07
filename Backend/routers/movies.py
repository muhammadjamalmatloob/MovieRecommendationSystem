from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import Annotated, List
from sqlalchemy.orm import Session
from neo4j import Session as Neo4jSession
import asyncio
import re

from routers.auth import get_current_user
from database.neo4j_database import get_neo4j_session
from database.pgsql_database import SessionLocal
from models.pgsql_models import Movies, Genres, MovieGenres
from models.pgsql_schemas import MovieResponse, GenreResponse, RateMovieRequest
from services.recommendation import (
    get_for_you_feed, get_friends_feed, get_trending, get_because_you_watched, hydrate_movies
)

router = APIRouter(
    prefix="/movies",
    tags=["movies"]
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

db_dependency = Annotated[Session, Depends(get_db)]
neo4j_dependency = Annotated[Neo4jSession, Depends(get_neo4j_session)]
user_dependency = Annotated[dict, Depends(get_current_user)]


@router.get("/genre/{genre_name}", response_model=List[MovieResponse])
async def get_movies_by_genre(genre_name: str, db: db_dependency):
    movies = (
        db.query(Movies)
        .join(MovieGenres, MovieGenres.movie_id == Movies.id)
        .join(Genres, Genres.id == MovieGenres.genre_id)
        .filter(Genres.name == genre_name)
        .all()
    )
    return movies

@router.get("/feed/foryou", response_model=List[dict])
async def for_you_feed(
    current_user: user_dependency,
    neo4j_db: neo4j_dependency,
    limit: int = 20
):
    raw = await get_for_you_feed(current_user["id"], neo4j_db, limit)
    return await hydrate_movies(raw)

@router.get("/feed/friends", response_model=List[dict])
async def friends_feed(
    current_user: user_dependency,
    neo4j_db: neo4j_dependency,
    limit: int = 20
):
    raw = await get_friends_feed(current_user["id"], neo4j_db, limit)
    return await hydrate_movies(raw)

@router.get("/feed/trending", response_model=List[dict])
async def trending_feed(neo4j_db: neo4j_dependency, limit: int = 20):
    raw = await get_trending(neo4j_db, limit)
    return await hydrate_movies(raw)

@router.get("/feed/because/{movie_id}", response_model=List[dict])
async def because_you_watched_feed(
    movie_id: int,
    current_user: user_dependency,
    neo4j_db: neo4j_dependency,
    limit: int = 10
):
    raw = await get_because_you_watched(current_user["id"], movie_id, neo4j_db, limit)
    return await hydrate_movies(raw)


@router.post("/{movie_id}/rate", status_code=status.HTTP_200_OK)
async def rate_movie(
    movie_id: int,
    rate_request: RateMovieRequest,
    current_user: user_dependency,
    db: db_dependency,
    neo4j_db: neo4j_dependency
):
    movie = db.query(Movies).filter(Movies.id == movie_id).first()
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found.")

    async def _neo4j_rated():
        loop = asyncio.get_event_loop()
        await asyncio.wait_for(loop.run_in_executor(None, lambda: neo4j_db.run(
            """
            MATCH (u:User {id: $user_id})
            MATCH (m:Movie {id: $movie_id})
            MERGE (u)-[r:RATED]->(m)
            SET r.stars     = $stars,
                r.timestamp = datetime()
            """,
            user_id=current_user["id"],
            movie_id=movie_id,
            stars=rate_request.stars
        ).consume()), timeout=3.0)

    try:
        await _neo4j_rated()
    except Exception:
        pass

    old_count = movie.ratings_count or 0
    old_avg = float(movie.avg_rating or 0.0)
    new_count = old_count + 1
    new_avg = ((old_avg * old_count) + float(rate_request.stars)) / new_count

    movie.ratings_count = new_count
    movie.avg_rating = round(new_avg, 2)
    db.commit()
    db.refresh(movie)

    return {
        "movie_id": movie_id,
        "avg_rating": movie.avg_rating,
        "ratings_count": movie.ratings_count
    }

async def _neo4j(fn, timeout: float = 3.0):
    loop = asyncio.get_event_loop()
    return await asyncio.wait_for(loop.run_in_executor(None, fn), timeout=timeout)

@router.get("/search", response_model=List[dict], status_code=status.HTTP_200_OK)
async def search_movies(
    query: str = Query(..., min_length=1, description="Search term for title, genre, or keyword"),
    neo4j_db: neo4j_dependency = None
):
    """
    Search movies based on partial string matching against titles, 
    genres, or metadata keywords stored within Neo4j.
    """
    if not query.strip():
        return []

    # Case-insensitive regex matching across movie attributes and related graph tags
    cypher = """
    MATCH (m:Movie)
    OPTIONAL MATCH (m)-[:HAS_GENRE]->(g:Genre)
    OPTIONAL MATCH (m)-[:HAS_KEYWORD]->(k:Keyword)
    WHERE m.title =~ $regex 
       OR g.name =~ $regex 
       OR k.name =~ $regex
    RETURN DISTINCT m.id AS movie_id
    LIMIT 40
    """
    
    # Prepping case-insensitive SQL-like wildcards into a safe regular expression format
    regex_pattern = f"(?i).*{re.escape(query.strip())}.*"
    
    try:
        records = await _neo4j(lambda: list(neo4j_db.run(cypher, regex=regex_pattern)))
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Neo4j search failed: {e}")

    # Map out target raw structures for your hydration module
    raw_movie_results = [{"movie_id": r["movie_id"]} for r in records if r["movie_id"] is not None]
    
    if not raw_movie_results:
        return []

    # Using the exact hydration service function from services/recommendation.py
    hydrated_movies = hydrate_movies(raw_movie_results)
    return hydrated_movies
