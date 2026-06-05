from fastapi import FastAPI, HTTPException, Depends, status
from sqlalchemy.orm import Session
from fastapi.middleware.cors import CORSMiddleware
from typing import Annotated

from routers.auth import get_current_user, get_db
from database.pgsql_database import engine, Base, SessionLocal
from database.pgsql_migrations import ensure_phase1_columns
import models.pgsql_models as pgsql_models
import routers.auth as auth
import routers.movies as movies
import routers.reviews as reviews
import routers.watchlist as watchlist
import routers.friends as friends
import routers.recommendations as recommendations
from models.pgsql_schemas import MovieInsert, MovieResponse

app = FastAPI()
app.include_router(auth.router)
app.include_router(auth.users_router)
app.include_router(movies.router)
app.include_router(reviews.router)
app.include_router(watchlist.router)
app.include_router(friends.router)
app.include_router(recommendations.router)
pgsql_models.Base.metadata.create_all(bind=engine)
ensure_phase1_columns(engine)

# ADD CORS MIDDLEWARE 
app.add_middleware(
    CORSMiddleware,
    # Add both ports to the allowed origins list
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174"
    ],  
    allow_credentials=True,
    allow_methods=["*"],                      
    allow_headers=["*"],                      
)

user_dependency = Annotated[Session, Depends(get_current_user)]
db_dependency = Annotated[Session, Depends(get_db)]

@app.get("/", status_code=status.HTTP_200_OK)
async def user(user: user_dependency, db: db_dependency):
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication failure.")
    return {"user": user}

@app.post("/insert_movie", status_code=status.HTTP_201_CREATED)
async def insert_movie(movie: MovieInsert, user: user_dependency, db: db_dependency):
    if not user:
        raise HTTPException(status_code=401, detail="User not authorized.")
    if movie.imdb_id:
        existing_movie = db.query(pgsql_models.Movies).filter(
            pgsql_models.Movies.imdb_id == movie.imdb_id
        ).first()
        if existing_movie:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"A movie with IMDb ID {movie.imdb_id} already exists."
            )
    new_movie = pgsql_models.Movies(
        imdb_id=movie.imdb_id,
        title=movie.title,
        tagline=movie.tagline,
        overview=movie.overview,
        release_date=movie.release_date,
        runtime_minutes=movie.runtime_minutes,
        language=movie.language,
        poster_url=movie.poster_url,
        trailer_url=movie.trailer_url,
        director=movie.director,
        writers=movie.writers,
        actors=movie.actors,
        studios=movie.studios
    )
    try:
        db.add(new_movie)
        db.commit()
        db.refresh(new_movie)
        return new_movie
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal server error: {str(e)}"
        )

@app.get("/get_movie/{title}", response_model=MovieResponse)
async def get_movie(title: str, user: user_dependency, db: db_dependency):
    if not user:
        raise HTTPException(status_code=401, detail="User not authorized.")
    movie = db.query(pgsql_models.Movies).filter(pgsql_models.Movies.title == title).first()
    if movie:
        return movie
    raise HTTPException(status_code=404, detail=f"\"{title}\" not found.")

