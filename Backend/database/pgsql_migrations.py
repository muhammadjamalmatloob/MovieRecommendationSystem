"""
Idempotent PGSQL migration helpers.

`Base.metadata.create_all()` only creates missing tables; it does NOT alter
existing tables. This module provides explicit `ALTER TABLE ... ADD COLUMN IF
NOT EXISTS` statements for additive schema changes introduced by the v8.1
refactor. All statements are safe to re-run on a database that has already been
migrated.

Run order: `ensure_phase1_columns()` must execute AFTER `Base.metadata.create_all()`
so that the `movies` table exists before we attempt to add columns to it.
"""

from sqlalchemy import text
from sqlalchemy.engine import Engine


def ensure_phase1_columns(engine: Engine) -> None:
    """Apply Phase 1 additive column migrations to the `movies` table.

    Adds (idempotently):
    - `tmdb_id`     : INTEGER NULL UNIQUE, indexed (bridge for credits/keywords)
    - `ratings_count`: INTEGER NULL DEFAULT 0  (denormalized aggregate)
    """
    statements = [
        "ALTER TABLE movies ADD COLUMN IF NOT EXISTS tmdb_id INTEGER",
        "CREATE UNIQUE INDEX IF NOT EXISTS ix_movies_tmdb_id ON movies (tmdb_id)",
        "ALTER TABLE movies ADD COLUMN IF NOT EXISTS ratings_count INTEGER DEFAULT 0",
    ]
    with engine.begin() as conn:
        for stmt in statements:
            conn.execute(text(stmt))
