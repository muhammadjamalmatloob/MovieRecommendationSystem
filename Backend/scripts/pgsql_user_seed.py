import os
import sys
import random
import pandas as pd
from dotenv import load_dotenv
from pathlib import Path

script_dir = Path(__file__).resolve().parent
base_dir = script_dir.parent
env_path = base_dir / '.env'

# Add Backend directory to sys.path for database module imports
sys.path.insert(0, str(base_dir))

load_dotenv(dotenv_path=env_path)

USERS_CSV = os.getenv("USERS_CSV")


def seed_pgsql_users():
    from services.auth_service import hash_password
    from database.pgsql_database import SessionLocal, engine, Base
    from models.pgsql_models import Users, Movies, Genres, MovieGenres, UserWatchlists  # noqa: F401
    from sqlalchemy import text

    if not USERS_CSV or not os.path.exists(USERS_CSV):
        print(f"Missing file: {USERS_CSV}")
        return

    # Ensure schema exists (idempotent — safe even if movie seeder already ran)
    print("Ensuring PostgreSQL schema exists (create_all)...")
    Base.metadata.create_all(bind=engine)

    print(f"Loading users from {USERS_CSV}...")
    df = pd.read_csv(USERS_CSV)
    df.columns = [c.strip() for c in df.columns]

    print(f"Parsing {len(df)} user records...")

    # Check for duplicate usernames in CSV and make them unique
    seen_usernames = {}
    def make_unique_username(username, idx):
        if username not in seen_usernames:
            seen_usernames[username] = 0
            return username
        seen_usernames[username] += 1
        suffix = seen_usernames[username]
        new_name = f"{username}_{suffix}"
        print(f"  Resolved duplicate username '{username}' (row {idx}) -> '{new_name}'")
        return new_name

    db = SessionLocal()
    try:
        # Check if users already exist
        existing_count = db.query(Users).count()
        if existing_count > 0:
            print(f"PostgreSQL users table already has {existing_count} users. Skipping seed.")
            return

        users_batch = []
        for idx, (_, row) in enumerate(df.iterrows()):
            name_parts = str(row['name']).strip().split(' ', 1)
            first_name = name_parts[0] if name_parts else str(row['name'])
            second_name = name_parts[1] if len(name_parts) > 1 else ""

            avatar_idx = random.randint(1, 56)
            profile = f"Avatar{avatar_idx}.svg"

            plain_pw = str(row['password'])
            password_hash = hash_password(plain_pw)

            username = make_unique_username(str(row['username']).strip(), idx)

            users_batch.append(Users(
                id=int(row['userId']),
                first_name=first_name,
                second_name=second_name,
                username=username,
                email=str(row['email']),
                password_hash=password_hash,
                profile=profile,
                friends=0
            ))

        db.bulk_save_objects(users_batch)
        db.commit()
        
        # Reset the autoincrement sequence so new inserts don't collide with seeded IDs
        db.execute(text("SELECT setval(pg_get_serial_sequence('users', 'id'), (SELECT MAX(id) FROM users))"))
        db.commit()
        
        print(f"Seeded {len(users_batch)} users into PostgreSQL successfully!")
    except Exception as e:
        db.rollback()
        print(f"Error seeding users: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_pgsql_users()
