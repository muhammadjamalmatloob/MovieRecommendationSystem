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

GENRES_CSV = os.getenv("GENRES_CSV")


def seed_pgsql_genres():
    if not GENRES_CSV or not os.path.exists(GENRES_CSV):
        print(f"[pgsql_genre_seed] Missing file: {GENRES_CSV}")
        return

    from database.pgsql_database import SessionLocal, engine, Base
    from models.pgsql_models import Genres

    print(f"[pgsql_genre_seed] Ensuring PGSQL schema exists...")
    Base.metadata.create_all(bind=engine)

    print(f"[pgsql_genre_seed] Loading genres from {GENRES_CSV}...")
    df = pd.read_csv(GENRES_CSV)
    df.columns = [c.strip() for c in df.columns]
    print(f"[pgsql_genre_seed] Parsed {len(df)} genre records.")

    db = SessionLocal()
    try:
        existing = db.query(Genres).count()
        if existing > 0:
            print(f"[pgsql_genre_seed] genres table already has {existing} rows. Skipping (idempotent).")
            return

        existing_ids = {g.id for g in db.query(Genres.id).all()}
        genre_objects = []
        skipped = 0
        for _, row in df.iterrows():
            try:
                gid = int(row['id'])
                gname = str(row['name']).strip()
                if not gname or gid in existing_ids:
                    skipped += 1
                    continue
                genre_objects.append(Genres(id=gid, name=gname))
                existing_ids.add(gid)
            except Exception as e:
                skipped += 1
                print(f"  [warn] Skipped genre row — {e}")

        print(f"[pgsql_genre_seed] Bulk-inserting {len(genre_objects)} genres (skipped {skipped})...")
        db.bulk_save_objects(genre_objects)
        db.commit()

        final = db.query(Genres).count()
        print(f"[pgsql_genre_seed] Done. genres={final}")

    except Exception as e:
        db.rollback()
        print(f"[pgsql_genre_seed] Error: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_pgsql_genres()
