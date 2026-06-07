from sqlalchemy import Column, ForeignKey, Integer, REAL, VARCHAR, TIMESTAMP, Text, CheckConstraint, Date, UniqueConstraint
from sqlalchemy.sql import func
from database.pgsql_database import Base

class Users(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    first_name = Column(VARCHAR(50), nullable=False)
    second_name = Column(VARCHAR(50), nullable=False)
    username = Column(VARCHAR(50), unique=True, nullable=False)
    password_hash = Column(VARCHAR(255), nullable=False)
    email = Column(VARCHAR(255), nullable=False)
    friends = Column(Integer, default=0)
    profile = Column(VARCHAR(255), default=None)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())


class Movies(Base):
    __tablename__ = "movies"

    id = Column(Integer, primary_key=True)
    imdb_id = Column(VARCHAR(15), unique=True, nullable=True)
    tmdb_id = Column(Integer, unique=True, nullable=True, index=True)
    title = Column(Text, nullable=False)
    tagline = Column(Text, nullable=True)
    overview = Column(Text, nullable=True)
    release_date = Column(Date, nullable=True)
    runtime_minutes = Column(Integer, CheckConstraint("runtime_minutes > 0"), nullable=False)
    language = Column(VARCHAR(50), default="English")  
    review_count = Column(Integer, default=0)
    avg_rating = Column(REAL, default=0.0)
    ratings_count = Column(Integer, default=0)
    poster_url = Column(VARCHAR(255), nullable=True)
    trailer_url = Column(VARCHAR(255), nullable=True)
    director = Column(Text, nullable=True)
    writers = Column(Text, nullable=True)
    actors = Column(Text, nullable=True)
    studios = Column(Text, nullable=True)


class Genres(Base):
    __tablename__ = "genres"

    id = Column(Integer, primary_key=True)
    name = Column(VARCHAR(50), unique=True, nullable=False)


class MovieGenres(Base):
    __tablename__ = "movie_genres"

    movie_id = Column(Integer, ForeignKey("movies.id", ondelete="CASCADE"), primary_key=True)
    genre_id = Column(Integer, ForeignKey("genres.id", ondelete="CASCADE"), primary_key=True)


class UserWatchlists(Base):
    __tablename__ = "user_watchlists"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    movie_id = Column(Integer, ForeignKey("movies.id", ondelete="CASCADE"), nullable=False)
    added_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    
    __table_args__ = (
        UniqueConstraint('user_id', 'movie_id', name='uix_user_movie_watchlist'),
    )
