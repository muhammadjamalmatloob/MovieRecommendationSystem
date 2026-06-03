from datetime import date, datetime
from pydantic import BaseModel

class MovieInsert(BaseModel):
    imdb_id: str | None = None
    title: str
    tagline: str | None = None
    overview: str | None = None
    release_date: date | None = None
    runtime_minutes: int | None = None
    language: str = "English"
    poster_url: str | None = None
    trailer_url: str | None = None
    director: str | None = None
    writers: str | None = None
    actors: str | None = None
    studios: str | None = None


class MovieResponse(BaseModel):
    id: int
    imdb_id: str | None = None
    title: str
    tagline: str | None
    overview: str | None
    release_date: date | None = None
    runtime_minutes: int | None = None
    language: str 
    review_count: int
    avg_rating: float
    poster_url: str | None
    trailer_url: str | None
    director: str | None = None
    writers: str | None = None
    actors: str | None = None
    studios: str | None = None

class Config:
        from_attributes = True


class UserWatchlistInsert(BaseModel):
    movie_id: int


class UserWatchlistResponse(BaseModel):
    user_id: int
    movie_id: int
    added_at: datetime


class GenreResponse(BaseModel):
    id: int
    name: str