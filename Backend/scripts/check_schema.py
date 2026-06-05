import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from database.pgsql_database import engine
from sqlalchemy import text

script_dir = Path(__file__).resolve().parent
base_dir = script_dir.parent if (script_dir.parent / '.env').exists() else script_dir
load_dotenv(dotenv_path=base_dir / '.env')
project_root = os.getenv("PROJECT_ROOT")
if project_root and project_root not in sys.path:
    sys.path.insert(0, project_root)


with engine.connect() as conn:
    result = conn.execute(text("SELECT column_name FROM information_schema.columns WHERE table_name='movies' ORDER BY ordinal_position"))
    cols = [r[0] for r in result]
    print('MOVIES columns:', cols)
    result = conn.execute(text("SELECT column_name FROM information_schema.columns WHERE table_schema='public' AND table_name IN ('genres','movie_genres','users','user_watchlists') ORDER BY table_name, ordinal_position"))
    for r in result:
        print(f'  {r[0]}.{r[1]}')
