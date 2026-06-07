import os
import sys
import random
import re
import pandas as pd
from dotenv import load_dotenv
from pathlib import Path
from sqlalchemy import text

_AVATAR_RE = re.compile(r"^Avatar(?:[1-9]|[1-4][0-9]|5[0-6])\.svg$")
_AVATAR_PREFIXES = ("avatars/", "/avatars/", "avatars\\", "/avatars\\")


def _normalize_avatar(raw):
    """Strip known path prefixes and validate against the auth.py regex.
    Falls back to a random AvatarN.svg if the value can't be normalized."""
    if not raw:
        return None
    candidate = str(raw).strip()
    for prefix in _AVATAR_PREFIXES:
        if candidate.startswith(prefix):
            candidate = candidate[len(prefix):]
            break
    candidate = candidate.lstrip("/\\")
    if _AVATAR_RE.match(candidate):
        return candidate
    return None

script_dir = Path(__file__).resolve().parent
base_dir = script_dir.parent
env_path = base_dir / '.env'
sys.path.insert(0, str(base_dir))
load_dotenv(dotenv_path=env_path)

USERS_CSV = os.getenv("USERS_CSV")


def _coalesce(val, default=None):
    if pd.isna(val):
        return default
    s = str(val).strip()
    return s if s else default


def seed_pgsql_users():
    if not USERS_CSV or not os.path.exists(USERS_CSV):
        print(f"[pgsql_user_seed] Missing file: {USERS_CSV}")
        return

    from services.auth_service import hash_password
    from database.pgsql_database import SessionLocal, engine, Base
    from models.pgsql_models import Users

    print(f"[pgsql_user_seed] Ensuring PGSQL schema exists...")
    Base.metadata.create_all(bind=engine)

    print(f"[pgsql_user_seed] Loading users from {USERS_CSV}...")
    df = pd.read_csv(USERS_CSV)
    df.columns = [c.strip() for c in df.columns]
    print(f"[pgsql_user_seed] Parsed {len(df)} user records.")

    seen_usernames = {}
    def make_unique(username: str, row_idx: int) -> str:
        if username not in seen_usernames:
            seen_usernames[username] = 0
            return username
        seen_usernames[username] += 1
        suffix = seen_usernames[username]
        new_name = f"{username}_{suffix}"
        print(f"  [warn] Duplicate username '{username}' (row {row_idx}) -> '{new_name}'")
        return new_name

    db = SessionLocal()
    try:
        existing = db.query(Users).count()
        if existing > 0:
            print(f"[pgsql_user_seed] users table already has {existing} rows. Skipping (idempotent).")
            return

        users_batch = []
        skipped = 0
        for idx, row in df.iterrows():
            try:
                user_id = int(row['id'])
                first_name = _coalesce(row.get('first_name'), "")
                second_name = _coalesce(row.get('last_name'), "")
                username_raw = _coalesce(row.get('username'), f"user{user_id}")
                email = _coalesce(row.get('email'), f"user{user_id}@example.com")
                plain_pw = str(row.get('password', ""))
                if not plain_pw or plain_pw.lower() == "nan":
                    skipped += 1
                    print(f"  [warn] Skipped user id={user_id} — missing password.")
                    continue
                profile = _normalize_avatar(row.get('profile')) or f"Avatar{random.randint(1, 56)}.svg"

                username = make_unique(username_raw, idx)
                password_hash = hash_password(plain_pw)

                users_batch.append(Users(
                    id=user_id,
                    first_name=first_name,
                    second_name=second_name,
                    username=username,
                    email=email,
                    password_hash=password_hash,
                    profile=profile,
                    friends=0
                ))
            except Exception as e:
                skipped += 1
                print(f"  [warn] Skipped user row idx={idx} — {e}")

        print(f"[pgsql_user_seed] Bulk-inserting {len(users_batch)} users (skipped {skipped})...")
        db.bulk_save_objects(users_batch)
        db.commit()

        db.execute(text(
            "SELECT setval(pg_get_serial_sequence('users', 'id'), "
            "(SELECT COALESCE(MAX(id), 1) FROM users))"
        ))
        db.commit()

        sample = db.query(Users).filter(Users.first_name == 'Noor').first()
        if sample:
            print(f"[pgsql_user_seed] Sample: Noor -> first='{sample.first_name}', second='{sample.second_name}', username='{sample.username}'")
            print(f"[pgsql_user_seed] bcrypt prefix: {sample.password_hash[:7]}")

        final = db.query(Users).count()
        print(f"[pgsql_user_seed] Done. users={final}")

    except Exception as e:
        db.rollback()
        print(f"[pgsql_user_seed] Error: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_pgsql_users()
