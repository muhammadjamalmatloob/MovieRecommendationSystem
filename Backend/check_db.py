import sys
sys.path.insert(0, ".")
from dotenv import load_dotenv
load_dotenv(".env")

import psycopg

# Check which databases exist using postgres superuser db
try:
    conn = psycopg.connect("host=localhost port=5432 user=postgres password=`1234567890-= dbname=postgres")
    cur = conn.cursor()
    cur.execute("SELECT datname FROM pg_database WHERE datname IN ('moviedb', 'movie_db')")
    rows = cur.fetchall()
    print("Found databases:", rows)

    # Check if tables exist in moviedb
    for dbname in [r[0] for r in rows]:
        try:
            c2 = psycopg.connect(f"host=localhost port=5432 user=postgres password=`1234567890-= dbname={dbname}")
            c2cur = c2.cursor()
            c2cur.execute("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename")
            tables = [t[0] for t in c2cur.fetchall()]
            print(f"  Tables in '{dbname}': {tables}")
            c2.close()
        except Exception as e:
            print(f"  Error connecting to {dbname}: {e}")
    conn.close()
except Exception as e:
    print("Connection error:", e)
