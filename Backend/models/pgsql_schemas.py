from datetime import datetime
from pydantic import BaseModel

class MovieInsert(BaseModel):
    imdb_id: str | None = None
    title: str
    release_year: int
    runtime_minutes: int
    poster_url: str | None = None
    trailer_url: str | None = None


class MovieResponse(BaseModel):
    id: int
    imdb_id: str | None
    title: str
    release_year: int
    runtime_minutes: int
    poster_url: str | None = None
    trailer_url: str | None = None


class UserWatchlistInsert(BaseModel):
    movie_id: int


class UserWatchlistResponse(BaseModel):
    user_id: int
    movie_id: int
    added_at: datetime