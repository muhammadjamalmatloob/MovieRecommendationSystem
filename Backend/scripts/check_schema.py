import sys
sys.path.insert(0, r"D:\CS\4thsem\Material\AI_ADMS_Project\src\MovieRecommendationSystem\Backend")
from database.pgsql_database import engine
from sqlalchemy import text

with engine.connect() as conn:
    result = conn.execute(text("SELECT column_name FROM information_schema.columns WHERE table_name='movies' ORDER BY ordinal_position"))
    cols = [r[0] for r in result]
    print('MOVIES columns:', cols)
    result = conn.execute(text("SELECT column_name FROM information_schema.columns WHERE table_schema='public' AND table_name IN ('genres','movie_genres','users','user_watchlists') ORDER BY table_name, ordinal_position"))
    for r in result:
        print(f'  {r[0]}.{r[1]}')
