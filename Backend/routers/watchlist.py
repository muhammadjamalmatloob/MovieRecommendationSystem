from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import Annotated, List
from sqlalchemy.orm import Session
from neo4j import Session as Neo4jSession

from routers.auth import get_current_user
from database.neo4j_database import get_neo4j_session
from database.pgsql_database import SessionLocal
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

    # Mirror: Neo4j
    neo4j_db.run(
        """
        MATCH (u:User {id: $uid})
        MATCH (m:Movie {id: $mid})
        MERGE (u)-[w:WANT_TO_WATCH]->(m)
        ON CREATE SET w.added_at = timestamp()
        """,
        uid=user["id"],
        mid=movie_id
    )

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

    # Mirror: Neo4j
    neo4j_db.run(
        """
        MATCH (u:User {id: $uid})-[w:WANT_TO_WATCH]->(m:Movie {id: $mid})
        DELETE w
        """,
        uid=user["id"],
        mid=movie_id
    )

    return None

@router.get("/check/{movie_id}")
async def is_in_watchlist(
    movie_id: int,
    user: user_dependency,
    db: db_dependency
):
    # O(log N) lookup in PostgreSQL
    existing = db.query(UserWatchlists).filter(
        UserWatchlists.user_id == user["id"],
        UserWatchlists.movie_id == movie_id
    ).first()
    
    return {"in_watchlist": existing is not None}
