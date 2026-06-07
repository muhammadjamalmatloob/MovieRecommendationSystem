@echo off
REM ========================================================
REM Movie Recommendation System - Complete Setup
REM ========================================================
REM This script automates the complete project setup
REM for both Backend and Frontend
REM ========================================================

setlocal enabledelayedexpansion
cd /d "%~dp0"

echo.
echo ========================================================
echo  Movie Recommendation System - Complete Setup
echo ========================================================
echo.
echo This script will set up both Backend and Frontend
echo.
echo Prerequisites:
echo   - Python 3.8+ must be installed
echo   - Node.js 16+ and npm must be installed
echo.

pause

REM Setup Backend
echo.
echo ========================================================
echo  Setting up Backend...
echo ========================================================
call setup-backend.bat
if errorlevel 1 (
    echo ERROR: Backend setup failed
    pause
    exit /b 1
)

REM Setup Frontend
echo.
echo ========================================================
echo  Setting up Frontend...
echo ========================================================
call setup-frontend.bat
if errorlevel 1 (
    echo ERROR: Frontend setup failed
    pause
    exit /b 1
)
REM Ask user if they want to continue with database setup
set /p continue="Do you want to seed initial data to databases? (y/n): "
if /i "%continue%"=="y" (
    
    REM Setup databases
    echo.
    echo ========================================================
    echo  Setting up Databases...
    echo ========================================================
    call backend\scripts\seed_all.bat
    if errorlevel 1 (
        echo ERROR: Database setup failed
        pause
        exit /b 1
    )
)

echo.
echo ========================================================
echo  COMPLETE SETUP FINISHED SUCCESSFULLY!
echo ========================================================
echo.
echo CRITICAL NEXT STEPS:
echo.
echo 1. CREATE .env FILE in project root directory with:
echo    URL_DATABASE=postgresql://username:1234567890^-=@localhost:5432/movie_db
echo    MONGO_URI=mongodb://localhost:27017/
echo    MONGO_DB_NAME=movie_db
echo    NEO4J_URI=bolt://localhost:7687
echo    NEO4J_USER=neo4j
echo    NEO4J_PASSWORD=1234567890^-=
echo.
echo 2. COPY .env TO Backend/ FOLDER (CRITICAL):
echo    - Copy the .env file into Backend/ directory
echo    - FastAPI runs from Backend/ and needs .env locally
echo.
echo 3. Start Backend (Terminal 1):
echo    cd Backend
echo    venv\Scripts\activate
echo    uvicorn main:app --reload --host 0.0.0.0 --port 8000
echo.
echo 4. Start Frontend (Terminal 2):
echo    cd Frontend
echo    npm run dev
echo.
echo ACCESS POINTS:
echo    Frontend:  http://localhost:5173
echo    Backend:   http://localhost:8000/docs
echo.
echo ========================================================
echo.
pause
