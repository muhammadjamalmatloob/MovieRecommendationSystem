from fastapi import APIRouter, Depends, HTTPException, status
from typing import Annotated
from sqlalchemy.orm import Session

from routers.auth import get_current_user
from database.pgsql_database import SessionLocal
from models.pgsql_models import UserWatchlists, Movies
from models.pgsql_schemas import UserWatchlistInsert, UserWatchlistResponse

router = APIRouter(
    prefix="/users/me/watchlist",
    tags=["watchlist"]
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

db_dependency = Annotated[Session, Depends(get_db)]
user_dependency = Annotated[dict, Depends(get_current_user)]


@router.get("/", response_model=list[UserWatchlistResponse])
async def get_watchlist(user: user_dependency, db: db_dependency):
    entries = db.query(UserWatchlists).filter(UserWatchlists.user_id == user["id"]).all()
    return entries


@router.post("/", status_code=status.HTTP_201_CREATED)
async def add_to_watchlist(
    watchlist_in: UserWatchlistInsert,
    user: user_dependency,
    db: db_dependency
):
    movie = db.query(Movies).filter(Movies.id == watchlist_in.movie_id).first()
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found.")

    existing = db.query(UserWatchlists).filter(
        UserWatchlists.user_id == user["id"],
        UserWatchlists.movie_id == watchlist_in.movie_id
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="Movie already in watchlist.")

    entry = UserWatchlists(user_id=user["id"], movie_id=watchlist_in.movie_id)
    db.add(entry)
    db.commit()
    return entry


@router.delete("/{movie_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_from_watchlist(
    movie_id: int,
    user: user_dependency,
    db: db_dependency
):
    entry = db.query(UserWatchlists).filter(
        UserWatchlists.user_id == user["id"],
        UserWatchlists.movie_id == movie_id
    ).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Watchlist entry not found.")

    db.delete(entry)
    db.commit()
