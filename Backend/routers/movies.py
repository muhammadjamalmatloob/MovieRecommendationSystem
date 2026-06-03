from fastapi import APIRouter, Depends
from typing import Annotated, List
from sqlalchemy.orm import Session
from neo4j import Session as Neo4jSession

from routers.auth import get_current_user
from database.neo4j_database import get_neo4j_session
from database.pgsql_database import SessionLocal
from models.pgsql_models import Movies, Genres, MovieGenres
from models.pgsql_schemas import MovieResponse, GenreResponse
from services.recommendation import get_for_you_feed, get_friends_feed, get_trending, get_because_you_watched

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
    current_user: Annotated[dict, Depends(get_current_user)],
    neo4j_db: neo4j_dependency,
    limit: int = 20
):
    return await get_for_you_feed(current_user["id"], neo4j_db, limit)

@router.get("/feed/friends", response_model=List[dict])
async def friends_feed(
    current_user: Annotated[dict, Depends(get_current_user)],
    neo4j_db: neo4j_dependency,
    limit: int = 20
):
    return await get_friends_feed(current_user["id"], neo4j_db, limit)

@router.get("/feed/trending", response_model=List[dict])
async def trending_feed(limit: int = 20):
    return await get_trending(limit)

@router.get("/feed/because/{movie_id}", response_model=List[dict])
async def because_you_watched_feed(
    movie_id: int,
    current_user: Annotated[dict, Depends(get_current_user)],
    neo4j_db: neo4j_dependency,
    limit: int = 10
):
    return await get_because_you_watched(current_user["id"], movie_id, neo4j_db, limit)
