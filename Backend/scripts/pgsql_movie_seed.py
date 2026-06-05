import os
import sys
import json
import pandas as pd
from dotenv import load_dotenv
from pathlib import Path
from datetime import datetime

script_dir = Path(__file__).resolve().parent
base_dir = script_dir.parent
env_path = base_dir / '.env'

# Add Backend directory to sys.path for database module imports
sys.path.insert(0, str(base_dir))

load_dotenv(dotenv_path=env_path)

MOVIES_CSV = os.getenv("MOVIES_CSV")
CREDITS_CSV = os.getenv("CREDITS_CSV")


def safe_json_parse(val):
    if pd.isna(val) or not isinstance(val, str):
        return []
    try:
        return json.loads(val.replace("'", '"'))
    except Exception:
        return []


def safe_extract_crew(crew_list, job):
    return ", ".join(set(
        member.get("name", "") for member in crew_list
        if isinstance(member, dict) and member.get("job") == job
    ))


def safe_extract_actors(cast_list, limit=10):
    return ", ".join(
        member.get("name", "") for member in cast_list[:limit]
        if isinstance(member, dict)
    )


def safe_extract_studios(production_companies):
    if not isinstance(production_companies, list):
        return ""
    return ", ".join(
        c.get("name", "") for c in production_companies
        if isinstance(c, dict)
    )


def parse_release_date(val):
    if pd.isna(val):
        return None
    try:
        return datetime.strptime(str(val).strip(), "%Y-%m-%d").date()
    except ValueError:
        pass
    try:
        return datetime.strptime(str(val).strip(), "%m/%d/%Y").date()
    except ValueError:
        pass
    return None


def parse_runtime(val):
    if pd.isna(val):
        return 90
    try:
        r = int(float(val))
        if r > 0:
            return r
    except (ValueError, TypeError):
        pass
    return 90


def seed_pgsql_movies():
    if not MOVIES_CSV or not os.path.exists(MOVIES_CSV):
        print(f"Missing file: {MOVIES_CSV}")
        return

    print(f"Loading movies from {MOVIES_CSV}...")
    df_m = pd.read_csv(MOVIES_CSV, low_memory=False)

    credits_df = None
    if CREDITS_CSV and os.path.exists(CREDITS_CSV):
        print(f"Loading credits from {CREDITS_CSV}...")
        credits_df = pd.read_csv(CREDITS_CSV)
        credits_df['id'] = pd.to_numeric(credits_df['id'], errors='coerce')

    print("Filtering and cleaning movie records...")
    df_m['id'] = pd.to_numeric(df_m['id'], errors='coerce')
    df_m = df_m.dropna(subset=['id', 'title'])
    df_m['id'] = df_m['id'].astype(int)
    df_m = df_m.drop_duplicates(subset=['id'])

    from database.pgsql_database import SessionLocal, engine, Base
    from models.pgsql_models import Movies, Genres, MovieGenres, Users, UserWatchlists  # noqa: F401 — registers all tables

    # Create all tables if they don't exist (idempotent — safe to run before uvicorn)
    print("Ensuring PostgreSQL schema exists (create_all)...")
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        existing_movies = db.query(Movies).count()
        if existing_movies > 0:
            print(f"PostgreSQL movies table already has {existing_movies} movies. Skipping seed.")
            print("  (Clear the table manually if you want to re-seed.)")
            return

        print("Parsing movies and building genre inserts...")
        movie_objects = []
        genre_set = {}
        movie_genre_rows = []

        for _, row in df_m.iterrows():
            movie_id = int(row['id'])
            genres = safe_json_parse(row.get('genres'))

            # Register genres
            for g in genres:
                gid = int(g.get("id", 0))
                gname = str(g.get("name", "")).strip()
                if gid and gname and gid not in genre_set:
                    genre_set[gid] = gname

            # Parse credits if available
            director = ""
            writers = ""
            actors = ""
            studios = ""
            if credits_df is not None:
                cred_row = credits_df[credits_df['id'] == movie_id]
                if not cred_row.empty:
                    cast = safe_json_parse(cred_row.iloc[0].get('cast'))
                    crew = safe_json_parse(cred_row.iloc[0].get('crew'))
                    director = safe_extract_crew(crew, "Director")
                    writers = safe_extract_crew(crew, "Writer")
                    actors = safe_extract_actors(cast, limit=10)
                    studios = safe_extract_studios(safe_json_parse(row.get('production_companies')))

            movie_objects.append(Movies(
                id=movie_id,
                imdb_id=str(row.get('imdb_id', "")).strip() if pd.notna(row.get('imdb_id')) else None,
                title=str(row['title']).strip(),
                tagline=str(row.get('tagline', "")).strip() if pd.notna(row.get('tagline')) else "",
                overview=str(row.get('overview', "")).strip() if pd.notna(row.get('overview')) else "",
                release_date=parse_release_date(row.get('release_date')),
                runtime_minutes=parse_runtime(row.get('runtime')),
                language=str(row.get('original_language', "en")).strip() if pd.notna(row.get('original_language')) else "en",
                poster_url=str(row.get('poster_path', "")).strip() if pd.notna(row.get('poster_path')) else None,
                director=director,
                writers=writers,
                actors=actors,
                studios=studios,
                review_count=0,
                avg_rating=0.0
            ))

            # Prepare movie-genre links
            for g in genres:
                gid = int(g.get("id", 0))
                if gid:
                    movie_genre_rows.append({"movie_id": movie_id, "genre_id": gid})

        # Batch insert genres
        print(f"Seeding {len(genre_set)} unique genres...")
        existing_genres = {g.id for g in db.query(Genres).all()}
        genre_objects = []
        for gid, gname in genre_set.items():
            if gid not in existing_genres:
                genre_objects.append(Genres(id=gid, name=gname))
        if genre_objects:
            db.bulk_save_objects(genre_objects)
            db.commit()

        # Batch insert movies
        print(f"Seeding {len(movie_objects)} movies...")
        db.bulk_save_objects(movie_objects)
        db.commit()

        # Batch insert movie-genre links
        print(f"Seeding {len(movie_genre_rows)} movie-genre links...")
        existing_links = set()
        for link in movie_genre_rows:
            key = (link["movie_id"], link["genre_id"])
            if key not in existing_links:
                existing_links.add(key)
                db.add(MovieGenres(movie_id=link["movie_id"], genre_id=link["genre_id"]))
        db.commit()

        print(f"Done! Movies: {len(movie_objects)} | Genres: {len(genre_set)} | Links: {len(movie_genre_rows)}")

    except Exception as e:
        db.rollback()
        print(f"Error seeding movies: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_pgsql_movies()
