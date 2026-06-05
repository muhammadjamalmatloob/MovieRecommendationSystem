from database.pgsql_database import SessionLocal
from sqlalchemy import text

db = SessionLocal()
try:
    db.execute(text("SELECT setval(pg_get_serial_sequence('users', 'id'), (SELECT MAX(id) FROM users))"))
    db.execute(text("SELECT setval(pg_get_serial_sequence('movies', 'id'), (SELECT MAX(id) FROM movies))"))
    db.commit()
    print("Sequences reset successfully!")
except Exception as e:
    db.rollback()
    print(f"Error resetting sequences: {e}")
finally:
    db.close()
