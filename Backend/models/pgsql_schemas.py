from datetime import date, datetime
from pydantic import BaseModel, Field

class MovieInsert(BaseModel):
    imdb_id: str | None = None
    tmdb_id: int | None = None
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
    tmdb_id: int | None = None
    title: str
    tagline: str | None
    overview: str | None
    release_date: date | None = None
    runtime_minutes: int | None = None
    language: str
    review_count: int
    avg_rating: float
    ratings_count: int = 0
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


class RateMovieRequest(BaseModel):
    stars: int = Field(..., ge=1, le=5, description="Rating scale 1-5")


class FriendRequestCreate(BaseModel):
    target_user_id: int


class FriendRequestAction(BaseModel):
    requester_user_id: int


class RecommendRequest(BaseModel):
    recipient_user_id: int
    movie_id: int
    note: str | None = None