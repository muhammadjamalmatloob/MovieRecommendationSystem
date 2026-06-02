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
    created_at: datetime
    oster_url: str | None = None
    trailer_url: str | None = None