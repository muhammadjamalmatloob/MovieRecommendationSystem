from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import Annotated, List
from sqlalchemy.orm import Session
from neo4j import Session as Neo4jSession
import asyncio
import re
from datetime import date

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


@router.get("/genres", response_model=List[str], status_code=status.HTTP_200_OK)
async def list_all_genres(db: db_dependency):
    """
    Catalog endpoint. Returns every distinct genre name from the genres table,
    alphabetically sorted. Used by the frontend Search filters.
    """
    def _q():
        return [row.name for row in db.query(Genres.name).order_by(Genres.name).all()]
    return await asyncio.to_thread(_q)


@router.get("/year-range", status_code=status.HTTP_200_OK)
async def get_year_range(db: db_dependency):
    """
    Returns the inclusive [min_year, max_year] of release dates in the
    catalogue, plus an array of decade labels ("1990s", "2000s", ...) for
    every decade that contains at least one movie. The frontend uses this
    to render the Release Era filter buttons dynamically instead of
    hardcoding a list that may drift away from the actual data.

    Response shape:
        {
            "min_year": 1990,
            "max_year": 2024,
            "decades": ["2020s", "2010s", "2000s", "1990s"]
        }
    """
    from sqlalchemy import func
    def _q():
        # MIN/MAX on release_date returns NULL if the table is empty;
        # guard with COALESCE so the endpoint always returns a valid shape.
        row = db.query(
            func.coalesce(func.min(func.extract("year", Movies.release_date)), 1990).label("min_y"),
            func.coalesce(func.max(func.extract("year", Movies.release_date)), 2024).label("max_y"),
        ).filter(Movies.release_date.isnot(None)).first()
        if not row or row.min_y is None or row.max_y is None:
            return {"min_year": 1990, "max_year": 2024, "decades": []}
        min_y = int(row.min_y)
        max_y = int(row.max_y)
        # Round down to start of decade; round max up to end of decade so the
        # current decade is always present.
        min_decade = (min_y // 10) * 10
        max_decade = (max_y // 10) * 10
        decades = []
        for d in range(max_decade, min_decade - 1, -10):
            decades.append(f"{d}s")
        return {"min_year": min_y, "max_year": max_y, "decades": decades}
    return await asyncio.to_thread(_q)


async def _neo4j(fn, timeout: float = 3.0):
    loop = asyncio.get_event_loop()
    return await asyncio.wait_for(loop.run_in_executor(None, fn), timeout=timeout)


@router.get("/search", response_model=List[dict], status_code=status.HTTP_200_OK)
async def search_movies(
    query: str | None = Query(None, description="Search term for title, genre, or keyword"),
    genres: str | None = Query(None, description="Comma-separated genre names (e.g. 'Drama,Sci-Fi')"),
    year_from: int | None = Query(None, ge=1900, le=2100),
    year_to:   int | None = Query(None, ge=1900, le=2100),
    neo4j_db: neo4j_dependency = None,
    limit: int = 40
):
    """
    Hardened search pipeline: Explicitly prevents fallback database leaking 
    when text search filters yield zero graph intersections.
    """
    has_text = bool(query and query.strip())
    genre_list = [g.strip() for g in (genres or "").split(",") if g.strip()]

    candidate_ids: List[int] = []

    # 1. GRAPH ACCELERATION STAGE
    if has_text:
        cypher = """
        MATCH (m:Movie)
        WHERE m.title =~ $regex
        WITH m
            OPTIONAL MATCH (m)-[:HAS_GENRE]->(g:Genre)
            OPTIONAL MATCH (m)-[:HAS_KEYWORD]->(k:Keyword)
        WITH m, 
            collect(DISTINCT g.name) AS genre_names,
            collect(DISTINCT k.name) AS keyword_names
        WHERE m.title =~ $regex
            OR ANY(gn IN genre_names WHERE gn =~ $regex)
            OR ANY(kn IN keyword_names WHERE kn =~ $regex)
        RETURN DISTINCT m.id AS movie_id
        LIMIT 300
        """
        # Escaping query syntax explicitly to handle punctuation entries cleanly
        regex_pattern = f"(?i).*{re.escape(query.strip())}.*"
        
        try:
            # Running clean thread assignment for synchronous driver configurations
            loop = asyncio.get_event_loop()
            records = await loop.run_in_executor(
                None, 
                lambda: list(neo4j_db.run(cypher, regex=regex_pattern))
            )
            candidate_ids = [r["movie_id"] for r in records if r.get("movie_id") is not None]
        except Exception as e:
            # Terminal log warning for deep diagnostic checking
            print(f"❌ [SEARCH ERROR] Neo4j routing failed: {e}")
            raise HTTPException(status_code=503, detail=f"Graph database query exception: {e}")

        # 🚨 THE CRITICAL FLOW GUARD: If the user explicitly typed a keyword search 
        # but nothing matched in Neo4j, stop immediately. Do not fall through to a database scan.
        if not candidate_ids:
            print(f"🔍 [SEARCH DEBUG] No graph nodes matched query text: '{query.strip()}'")
            return []

    # 2. POSTGRESQL FILTER STAGE
    def _filter_ids():
        from database.pgsql_database import SessionLocal as _SessionLocal
        sess = _SessionLocal()
        try:
            q = sess.query(Movies.id)
            
            # If text search ran, force the query to strictly match those specific IDs
            if has_text:
                q = q.filter(Movies.id.in_(candidate_ids))
            elif not genre_list and year_from is None and year_to is None:
                # Security boundary: If no text, no genres, and no years are specified, 
                # don't return everything. Return empty to protect engine serialization.
                return []

            # Additional conditional field matching
            if year_from is not None:
                q = q.filter(Movies.release_date >= date(year_from, 1, 1))
            if year_to is not None:
                q = q.filter(Movies.release_date <= date(year_to, 12, 31))
            
            if genre_list:
                q = (
                    q.join(MovieGenres, MovieGenres.movie_id == Movies.id)
                     .join(Genres,       Genres.id == MovieGenres.genre_id)
                     .filter(Genres.name.in_(genre_list))
                     .distinct()
                )
            
            # Fetch slice
            q = q.limit(limit)
            return [row.id for row in q.all()]
        finally:
            sess.close()

    filtered_ids = await asyncio.to_thread(_filter_ids)

    if not filtered_ids:
        return []

    # 3. HYDRATION AND DELIVERY STAGE
    payload = [{"movie_id": mid} for mid in filtered_ids]
    
    print(f"🚀 [SEARCH SUCCESS] Hydrating {len(payload)} matching records for target query: '{query}'")
    
    # Clean check for async/sync invocation matching your service architecture
    if asyncio.iscoroutinefunction(hydrate_movies):
        return await hydrate_movies(payload)
    return hydrate_movies(payload)


@router.get("/{movie_id}", response_model=List[dict], status_code=status.HTTP_200_OK)
async def get_movie_by_id(
    movie_id: int,
    current_user: user_dependency,
    db: db_dependency,
    neo4j_db: neo4j_dependency
):
    """
    Direct movie lookup by id. Returns the same hydrate_movies envelope shape
    ({movie: {...}, score: 0}) as the feed endpoints so the frontend can
    consume it through mapMovieFromApi with no special casing.
    """
    def _load_movie():
        return db.query(Movies).filter(Movies.id == movie_id).first()

    movie = await asyncio.to_thread(_load_movie)
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found.")
    return await hydrate_movies([{"movie_id": movie_id, "score": 0}])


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

