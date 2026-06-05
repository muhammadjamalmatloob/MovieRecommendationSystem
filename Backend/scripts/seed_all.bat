@echo off
REM seed_all.bat — Orchestrates all 5 seeders in strict relational order
REM Usage (from Backend/ dir): scripts\seed_all.bat
REM Usage (from scripts/ dir): seed_all.bat
REM Requires: venv activated (pip install -r requirements.txt)

REM Resolve absolute paths regardless of CWD
set "SCRIPT_DIR=%~dp0"
REM Strip trailing backslash from SCRIPT_DIR
if "%SCRIPT_DIR:~-1%"=="\" set "SCRIPT_DIR=%SCRIPT_DIR:~0,-1%"

REM Backend dir is parent of scripts dir
for %%I in ("%SCRIPT_DIR%\..") do set "BACKEND_DIR=%%~fI"
for %%I in ("%BACKEND_DIR%\..") do set "PROJECT_DIR=%%~fI"
set "DATASET_DIR=%PROJECT_DIR%\dataset"

REM Set environment variables for CSV paths (overrides .env values)
set "MOVIES_CSV=%DATASET_DIR%\movies_metadata.csv"
set "CREDITS_CSV=%DATASET_DIR%\credits.csv"
set "KEYWORDS_CSV=%DATASET_DIR%\keywords.csv"
set "REVIEWS_CSV=%DATASET_DIR%\reviews_with_metadata.csv"
set "USERS_CSV=%DATASET_DIR%\users_record.csv"

set "PYTHON_EXE=%BACKEND_DIR%\venv\Scripts\python.exe"

echo === Phase 9 Unified Seeding Pipeline ===
echo.
echo Backend dir : %BACKEND_DIR%
echo Dataset dir : %DATASET_DIR%
echo Python      : %PYTHON_EXE%
echo.

REM Verify Python exists
if not exist "%PYTHON_EXE%" (
    echo ERROR: venv Python not found at %PYTHON_EXE%
    echo Make sure you have created and activated the venv from the Backend/ directory.
    exit /b 1
)

REM Verify dataset files exist
if not exist "%MOVIES_CSV%" (
    echo ERROR: movies_metadata.csv not found at %MOVIES_CSV%
    exit /b 1
)
if not exist "%USERS_CSV%" (
    echo ERROR: users_record.csv not found at %USERS_CSV%
    exit /b 1
)
if not exist "%REVIEWS_CSV%" (
    echo ERROR: reviews_with_metadata.csv not found at %REVIEWS_CSV%
    exit /b 1
)

echo Step 1/5: PostgreSQL Movies ^& Genres Seeding...
"%PYTHON_EXE%" "%SCRIPT_DIR%\pgsql_movie_seed.py"
if %ERRORLEVEL% neq 0 (
    echo FAILED at Step 1 - PostgreSQL movie seeding
    exit /b 1
)
echo Step 1/5 DONE.
echo.

echo Step 2/5: PostgreSQL Users Seeding...
"%PYTHON_EXE%" "%SCRIPT_DIR%\pgsql_user_seed.py"
if %ERRORLEVEL% neq 0 (
    echo FAILED at Step 2 - PostgreSQL user seeding
    exit /b 1
)
echo Step 2/5 DONE.
echo.

echo Step 3/5: MongoDB Reviews Seeding...
"%PYTHON_EXE%" "%SCRIPT_DIR%\mongodb_seed.py"
if %ERRORLEVEL% neq 0 (
    echo FAILED at Step 3 - MongoDB review seeding
    exit /b 1
)
echo Step 3/5 DONE.
echo.

echo Step 4/5: Neo4j Catalog + Social Graph Seeding...
"%PYTHON_EXE%" "%SCRIPT_DIR%\neo4j_seed.py"
if %ERRORLEVEL% neq 0 (
    echo FAILED at Step 4 - Neo4j catalog seeding
    exit /b 1
)
echo Step 4/5 DONE.
echo.

echo Step 5/5: Neo4j Review Linker (mongo_id bridge)...
"%PYTHON_EXE%" "%SCRIPT_DIR%\neo4j_review_linker.py"
if %ERRORLEVEL% neq 0 (
    echo FAILED at Step 5 - Neo4j review linking
    exit /b 1
)
echo Step 5/5 DONE.
echo.

echo ============================================
echo  All 5 seeders completed successfully!
echo ============================================
echo.
echo Verification counts:
"%PYTHON_EXE%" -c "import sys; sys.path.insert(0,'%BACKEND_DIR%'); from dotenv import load_dotenv; load_dotenv('%BACKEND_DIR%\\.env'); from database.pgsql_database import SessionLocal; from models.pgsql_models import Movies, Users, Genres; db=SessionLocal(); print(f'  PostgreSQL Movies : {db.query(Movies).count()}'); print(f'  PostgreSQL Users  : {db.query(Users).count()}'); print(f'  PostgreSQL Genres : {db.query(Genres).count()}'); db.close()"
