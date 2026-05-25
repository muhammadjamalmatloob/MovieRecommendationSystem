from pydantic import BaseModel

from datetime import datetime

class CreateUserRequest(BaseModel):
    username: str
    password: str
    confirm_password: str
    email: str


class Token(BaseModel):
    access_token: str
    token_type: str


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
    created_at: datetime
