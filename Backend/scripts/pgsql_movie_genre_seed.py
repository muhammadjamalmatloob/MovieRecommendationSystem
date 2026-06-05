import os
import sys
import pandas as pd
from dotenv import load_dotenv
from pathlib import Path

script_dir = Path(__file__).resolve().parent
base_dir = script_dir.parent
env_path = base_dir / '.env'
sys.path.insert(0, str(base_dir))
load_dotenv(dotenv_path=env_path)

MOVIE_GENRES_CSV = os.getenv("MOVIE_GENRES_CSV")


def seed_pgsql_movie_genres():
    if not MOVIE_GENRES_CSV or not os.path.exists(MOVIE_GENRES_CSV):
        print(f"[pgsql_movie_genre_seed] Missing file: {MOVIE_GENRES_CSV}")
        return

    from database.pgsql_database import SessionLocal, engine, Base
    from models.pgsql_models import MovieGenres, Movies, Genres

    print(f"[pgsql_movie_genre_seed] Ensuring PGSQL schema exists...")
    Base.metadata.create_all(bind=engine)

    print(f"[pgsql_movie_genre_seed] Loading movie-genres from {MOVIE_GENRES_CSV}...")
    df = pd.read_csv(MOVIE_GENRES_CSV)
    df.columns = [c.strip() for c in df.columns]
    print(f"[pgsql_movie_genre_seed] Parsed {len(df)} movie-genre link records.")

    db = SessionLocal()
    try:
        existing = db.query(MovieGenres).count()
        if existing > 0:
            print(f"[pgsql_movie_genre_seed] movie_genres table already has {existing} rows. Skipping (idempotent).")
            return

        valid_movie_ids = {m.id for m in db.query(Movies.id).all()}
        valid_genre_ids = {g.id for g in db.query(Genres.id).all()}
        print(f"[pgsql_movie_genre_seed] FK pool: {len(valid_movie_ids)} movies, {len(valid_genre_ids)} genres")

        seen_pairs = set()
        link_objects = []
        skipped_no_movie = 0
        skipped_no_genre = 0
        skipped_dup = 0
        for _, row in df.iterrows():
            try:
                movie_id = int(row['movie_id'])
                genre_id = int(row['genre_id'])
            except (ValueError, TypeError, KeyError):
                continue
            if movie_id not in valid_movie_ids:
                skipped_no_movie += 1
                continue
            if genre_id not in valid_genre_ids:
                skipped_no_genre += 1
                continue
            key = (movie_id, genre_id)
            if key in seen_pairs:
                skipped_dup += 1
                continue
            seen_pairs.add(key)
            link_objects.append(MovieGenres(movie_id=movie_id, genre_id=genre_id))

        print(f"[pgsql_movie_genre_seed] Inserting {len(link_objects)} links "
              f"(skipped: no_movie={skipped_no_movie}, no_genre={skipped_no_genre}, dup={skipped_dup})...")
        db.bulk_save_objects(link_objects)
        db.commit()

        final = db.query(MovieGenres).count()
        print(f"[pgsql_movie_genre_seed] Done. movie_genres={final}")

    except Exception as e:
        db.rollback()
        print(f"[pgsql_movie_genre_seed] Error: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_pgsql_movie_genres()
