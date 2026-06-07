import os
import sys
import pandas as pd
from dotenv import load_dotenv
from pathlib import Path
from datetime import datetime
from sqlalchemy import text

script_dir = Path(__file__).resolve().parent
base_dir = script_dir.parent
env_path = base_dir / '.env'
sys.path.insert(0, str(base_dir))
load_dotenv(dotenv_path=env_path)

MOVIES_UPDATED_CSV = os.getenv("MOVIES_UPDATED_CSV") or os.getenv("MOVIES_CSV")


def _to_int_or_none(val):
    if pd.isna(val):
        return None
    try:
        return int(float(val))
    except (ValueError, TypeError):
        return None


def _to_str_or_none(val):
    if pd.isna(val):
        return None
    s = str(val).strip()
    return s if s else None


def _parse_release_date(val):
    if pd.isna(val):
        return None
    raw = str(val).strip()
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
    return None


def _parse_runtime(val):
    r = _to_int_or_none(val)
    return r if (r is not None and r > 0) else 90


def seed_pgsql_movies():
    if not MOVIES_UPDATED_CSV or not os.path.exists(MOVIES_UPDATED_CSV):
        print(f"[pgsql_movie_seed] Missing file: {MOVIES_UPDATED_CSV}")
        return

    from database.pgsql_database import SessionLocal, engine, Base
    from models.pgsql_models import Movies
    from database.pgsql_migrations import ensure_phase1_columns

    print(f"[pgsql_movie_seed] Ensuring PGSQL schema + Phase 1 columns...")
    Base.metadata.create_all(bind=engine)
    ensure_phase1_columns(engine)

    print(f"[pgsql_movie_seed] Loading movies from {MOVIES_UPDATED_CSV}...")
    df = pd.read_csv(MOVIES_UPDATED_CSV)
    df.columns = [c.strip() for c in df.columns]

    df['id'] = pd.to_numeric(df['id'], errors='coerce')
    df = df.dropna(subset=['id', 'title'])
    df['id'] = df['id'].astype(int)
    df = df.drop_duplicates(subset=['id'])
    print(f"[pgsql_movie_seed] Parsed {len(df)} unique movies from CSV.")

    db = SessionLocal()
    try:
        existing = db.query(Movies).count()
        if existing > 0:
            print(f"[pgsql_movie_seed] movies table already has {existing} rows. Skipping (idempotent).")
            return

        movie_objects = []
        skipped = 0
        for _, row in df.iterrows():
            movie_id = int(row['id'])
            tmdb_id = _to_int_or_none(row.get('tmdb_id'))
            tagline = _to_str_or_none(row.get('tagline'))
            overview = _to_str_or_none(row.get('overview'))
            poster_url = _to_str_or_none(row.get('poster_url'))
            trailer_url = _to_str_or_none(row.get('trailer_url'))
            director = _to_str_or_none(row.get('director'))
            writers = _to_str_or_none(row.get('writers'))
            actors = _to_str_or_none(row.get('actors'))
            studios = _to_str_or_none(row.get('studios'))
            language = _to_str_or_none(row.get('language')) or "English"

            review_count = _to_int_or_none(row.get('review_count')) or 0
            ratings_count = _to_int_or_none(row.get('ratings_count')) or 0
            avg_rating = float(row.get('avg_rating')) if pd.notna(row.get('avg_rating')) else 0.0
            avg_rating = round(avg_rating, 2)

            try:
                movie_objects.append(Movies(
                    id=movie_id,
                    imdb_id=None,
                    tmdb_id=tmdb_id,
                    title=str(row['title']).strip(),
                    tagline=tagline,
                    overview=overview,
                    release_date=_parse_release_date(row.get('release_date')),
                    runtime_minutes=_parse_runtime(row.get('runtime_minutes')),
                    language=language,
                    review_count=review_count,
                    avg_rating=avg_rating,
                    ratings_count=ratings_count,
                    poster_url=poster_url,
                    trailer_url=trailer_url,
                    director=director,
                    writers=writers,
                    actors=actors,
                    studios=studios
                ))
            except Exception as e:
                skipped += 1
                print(f"  [warn] Skipped movie id={movie_id} ('{row.get('title')}') — {e}")

        print(f"[pgsql_movie_seed] Bulk-inserting {len(movie_objects)} movies (skipped {skipped})...")
        db.bulk_save_objects(movie_objects)
        db.commit()

        db.execute(text(
            "SELECT setval(pg_get_serial_sequence('movies', 'id'), "
            "(SELECT COALESCE(MAX(id), 1) FROM movies))"
        ))
        db.commit()

        final = db.query(Movies).count()
        with_tmdb = db.query(Movies).filter(Movies.tmdb_id.isnot(None)).count()
        print(f"[pgsql_movie_seed] Done. movies={final}, with_tmdb_id={with_tmdb}")

    except Exception as e:
        db.rollback()
        print(f"[pgsql_movie_seed] Error: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_pgsql_movies()
