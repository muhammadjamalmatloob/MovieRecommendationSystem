@echo off
REM ============================================================
REM seed_all.bat — Orchestrates all 12 seeders in strict order.
REM Usage:   Backend\scripts\seed_all.bat
REM Equiv:   bash Backend/scripts/seed_all.sh
REM
REM Pipeline:
REM   Phase 1 (PGSQL Foundation):  movies, genres, movie-genres, users
REM   Phase 2 (PGSQL Derived):     watchlists
REM   Phase 3 (MongoDB):            reviews
REM   Phase 4 (Neo4j):             movies, genres, edges, users, friends,
REM                                reviews, ratings, likes, watchlist mirror
REM   Phase 5 (Redis):             watchlist cache
REM
REM All seeders are idempotent — re-running produces the same end state.
REM ============================================================

setlocal EnableExtensions EnableDelayedExpansion

REM ---- Locate script directory (handles spaces in paths) ----
set "SCRIPT_DIR=%~dp0"
if "%SCRIPT_DIR:~-1%"=="\" set "SCRIPT_DIR=%SCRIPT_DIR:~0,-1%"

REM ---- Resolve project root and dataset dir ----
for %%I in ("%SCRIPT_DIR%") do set "BACKEND_DIR=%%~dpI"
set "DATASET_DIR=%BACKEND_DIR%..\dataset"

REM ---- Resolve Python interpreter (prefer project venv, then PATH) ----
set "PYTHON_EXE="
if exist "%BACKEND_DIR%venv\Scripts\python.exe" set "PYTHON_EXE=%BACKEND_DIR%venv\Scripts\python.exe"
if not defined PYTHON_EXE (
    where py >nul 2>&1
    if not errorlevel 1 set "PYTHON_EXE=py"
)
if not defined PYTHON_EXE (
    where python >nul 2>&1
    if not errorlevel 1 set "PYTHON_EXE=python"
)
if not defined PYTHON_EXE (
    echo [ERROR] No Python interpreter found. Activate Backend\venv or install Python.
    exit /b 1
)

echo ============================================================
echo  Polyglot Movie Recommendation System - 12-Step Seed Pipeline
echo ============================================================
echo  Backend : %BACKEND_DIR%
echo  Dataset : %DATASET_DIR%
echo  Python  : %PYTHON_EXE%
echo.

REM ---- Export dataset env vars (shared across all 12 seeders) ----
set "MOVIES_UPDATED_CSV=%DATASET_DIR%\movies_updated.csv"
set "GENRES_CSV=%DATASET_DIR%\genres.csv"
set "MOVIE_GENRES_CSV=%DATASET_DIR%\movie-genres.csv"
set "USERS_CSV=%DATASET_DIR%\users.csv"
set "RATINGS_CSV=%DATASET_DIR%\ratings.csv"
set "REVIEWS_CSV_UPDATED=%DATASET_DIR%\reviews_with_metadata_updated.csv"
set "REVIEW_LIKES_CSV=%DATASET_DIR%\review_likes_dummy.csv"
set "USER_FRIENDS_CSV=%DATASET_DIR%\user_friends.csv"
set "USER_FRIEND_REQUESTS_CSV=%DATASET_DIR%\user_friend_requests.csv"
set "USER_RECOMMENDATIONS_CSV=%DATASET_DIR%\user_recommendations.csv"
set "KEYWORDS_CSV=%DATASET_DIR%\keywords.csv"
set "CREDITS_CSV=%DATASET_DIR%\credits.csv"
set "MOVIES_CSV=%DATASET_DIR%\movies_updated.csv"
set "REVIEWS_CSV=%DATASET_DIR%\reviews_with_metadata_updated.csv"

REM ============================================================
REM  Phase 1: PGSQL Foundation
REM ============================================================
echo --- Phase 1: PGSQL Foundation ---

echo [Step 1.1/12] pgsql_movie_seed.py
"%PYTHON_EXE%" "%SCRIPT_DIR%\pgsql_movie_seed.py"
if errorlevel 1 goto :abort

echo [Step 1.2/12] pgsql_genre_seed.py
"%PYTHON_EXE%" "%SCRIPT_DIR%\pgsql_genre_seed.py"
if errorlevel 1 goto :abort

echo [Step 1.3/12] pgsql_movie_genre_seed.py
"%PYTHON_EXE%" "%SCRIPT_DIR%\pgsql_movie_genre_seed.py"
if errorlevel 1 goto :abort

echo [Step 1.4/12] pgsql_user_seed.py
"%PYTHON_EXE%" "%SCRIPT_DIR%\pgsql_user_seed.py"
if errorlevel 1 goto :abort

REM ============================================================
REM  Phase 2: PGSQL Derived
REM ============================================================
echo.
echo --- Phase 2: PGSQL Derived ---

echo [Step 2/12] pgsql_watchlist_seed.py
"%PYTHON_EXE%" "%SCRIPT_DIR%\pgsql_watchlist_seed.py"
if errorlevel 1 goto :abort

REM ============================================================
REM  Phase 3: MongoDB
REM ============================================================
echo.
echo --- Phase 3: MongoDB ---

echo [Step 3/12] mongodb_seed.py
"%PYTHON_EXE%" "%SCRIPT_DIR%\mongodb_seed.py"
if errorlevel 1 goto :abort

REM ============================================================
REM  Phase 4: Neo4j
REM ============================================================
echo.
echo --- Phase 4: Neo4j ---

echo [Step 4.1/12] neo4j_seed.py
"%PYTHON_EXE%" "%SCRIPT_DIR%\neo4j_seed.py"
if errorlevel 1 goto :abort

echo [Step 4.2/12] neo4j_review_linker.py
"%PYTHON_EXE%" "%SCRIPT_DIR%\neo4j_review_linker.py"
if errorlevel 1 goto :abort

echo [Step 4.3/12] neo4j_rating_seed.py
"%PYTHON_EXE%" "%SCRIPT_DIR%\neo4j_rating_seed.py"
if errorlevel 1 goto :abort

echo [Step 4.4/12] neo4j_likes_seed.py
"%PYTHON_EXE%" "%SCRIPT_DIR%\neo4j_likes_seed.py"
if errorlevel 1 goto :abort

echo [Step 4.5/12] neo4j_watchlist_mirror.py
"%PYTHON_EXE%" "%SCRIPT_DIR%\neo4j_watchlist_mirror.py"
if errorlevel 1 goto :abort

echo [Step 4.6/12] neo4j_friend_request_seed.py
"%PYTHON_EXE%" "%SCRIPT_DIR%\neo4j_friend_request_seed.py"
if errorlevel 1 goto :abort

echo [Step 4.7/12] neo4j_recommendation_seed.py
"%PYTHON_EXE%" "%SCRIPT_DIR%\neo4j_recommendation_seed.py"
if errorlevel 1 goto :abort

REM ============================================================
REM  Phase 5: Redis
REM ============================================================
echo.
echo --- Phase 5: Redis ---

echo [Step 5/12] redis_watchlist_seed.py
"%PYTHON_EXE%" "%SCRIPT_DIR%\redis_watchlist_seed.py"
if errorlevel 1 goto :abort

echo.
echo ============================================================
echo  All 12 seeders completed successfully!
echo ============================================================
endlocal
exit /b 0

:abort
echo.
echo [ERROR] Pipeline aborted due to a failing step.
echo Fix the failing seeder and re-run.
endlocal
exit /b 1
