@echo off
REM ========================================================
REM Movie Recommendation System - Backend Setup Script
REM ========================================================
REM This script automates the backend setup process
REM It creates a virtual environment, installs dependencies,
REM and provides instructions for running the server
REM ========================================================

setlocal enabledelayedexpansion
cd /d "%~dp0"

echo.
echo ========================================================
echo  Movie Recommendation System - Backend Setup
echo ========================================================
echo.

REM ========================================================
REM Python Discovery Matrix
REM Searches for Python 3.11, 3.12, or 3.13 in order:
REM   1. Default python in PATH
REM   2. Python launcher (py -3.13 / py -3.12)
REM   3. Custom user install path
REM ========================================================
set PYTHON_CMD=

REM Step A: Check if default python is 3.11, 3.12, or 3.13
python --version >nul 2>&1
if not errorlevel 1 (
    for /f "tokens=2 delims= " %%I in ('python --version') do (
        for /f "tokens=1,2 delims=." %%a in ("%%I") do (
            if %%a==3 (
                if %%b==11 set PYTHON_CMD=python
                if %%b==12 set PYTHON_CMD=python
                if %%b==13 set PYTHON_CMD=python
            )
        )
    )
)

REM Step B: Fallback to Python Launcher (py -3.x)
REM Capture stdout only; if it contains "Python", the runtime is real.
if "%PYTHON_CMD%"=="" (
    py -3.13 --version 2>nul | findstr /b "Python" >nul
    if not errorlevel 1 set PYTHON_CMD=py -3.13
)

if "%PYTHON_CMD%"=="" (
    py -3.12 --version 2>nul | findstr /b "Python" >nul
    if not errorlevel 1 set PYTHON_CMD=py -3.12
)

if "%PYTHON_CMD%"=="" (
    py -3.11 --version 2>nul | findstr /b "Python" >nul
    if not errorlevel 1 set PYTHON_CMD=py -3.11
)

REM Step C: If still not found, check custom user install paths
if not defined PYTHON_CMD (
    if exist "%USERPROFILE%\AppData\Local\Programs\Python\Python313\python.exe" (
        set PYTHON_CMD="%USERPROFILE%\AppData\Local\Programs\Python\Python313\python.exe"
    ) else if exist "%USERPROFILE%\AppData\Local\Programs\Python\Python312\python.exe" (
        set PYTHON_CMD="%USERPROFILE%\AppData\Local\Programs\Python\Python312\python.exe"
    ) else if exist "C:\Python313\python.exe" (
        set PYTHON_CMD="C:\Python313\python.exe"
    ) else if exist "C:\Python312\python.exe" (
        set PYTHON_CMD="C:\Python312\python.exe"
    )
)

REM Step D: If all discovery checks failed, show error
if not defined PYTHON_CMD (
    echo.
    echo ========================================================
    echo  ERROR: No compatible Python version found
    echo ========================================================
    echo.
    echo This project requires Python 3.11, 3.12, or 3.13.
    echo.
    echo Please install one of these versions from:
    echo   https://www.python.org/downloads/
    echo.
    echo If you have a compatible Python installed at a custom
    echo location, edit this script and set PYTHON_CMD manually
    echo to the full path of your python executable.
    pause
    exit /b 1
)

REM Validate the discovered Python runs correctly
%PYTHON_CMD% --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Discovered Python command failed: %PYTHON_CMD%
    pause
    exit /b 1
)

echo [1/4] Python version check: OK
%PYTHON_CMD% --version
echo.

REM Navigate to Backend directory (CASE SENSITIVE: Backend not backend)
cd Backend
if errorlevel 1 (
    echo ERROR: Could not navigate to Backend directory
    pause
    exit /b 1
)

echo [2/4] Creating virtual environment...
if exist venv (
    echo Virtual environment already exists. Skipping creation.
) else (
    %PYTHON_CMD% -m venv venv
    if errorlevel 1 (
        echo ERROR: Failed to create virtual environment
        pause
        exit /b 1
    )
    echo Virtual environment created successfully
)
echo.

REM Activate virtual environment
echo [3/4] Activating virtual environment...
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo ERROR: Failed to activate virtual environment
    pause
    exit /b 1
)
echo Virtual environment activated
echo.

REM Install dependencies
echo [4/4] Installing dependencies from requirements.txt...
pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)
echo Dependencies installed successfully
echo.

echo ========================================================
echo  Backend Setup Complete!
echo ========================================================
echo.
echo.
echo NEXT STEPS:
echo 1. Create a .env file in the root project directory
echo    AND copy it to the Backend/ folder
echo    (FastAPI runs from Backend/ and needs .env locally)
echo.
echo 2. Configure environment variables in your .env file:
echo    URL_DATABASE=postgresql://username:1234567890^-=@localhost:5432/movie_db
echo    MONGO_URI=mongodb://localhost:27017/
echo    MONGO_DB_NAME=movie_db
echo    NEO4J_URI=bolt://localhost:7687
echo    NEO4J_USER=neo4j
echo    NEO4J_PASSWORD=1234567890^-=
echo.
echo 3. Start the backend server by running:
echo    cd Backend
echo    venv\Scripts\activate
echo    uvicorn main:app --reload --host 0.0.0.0 --port 8000
echo.
echo    NOTE: Command is 'uvicorn main:app' NOT 'uvicorn app.main:app'
echo          (main.py is in Backend/ root, not Backend/app/)
echo.
echo 4. Access API documentation at:
echo    http://localhost:8000/docs (Swagger UI)
echo    http://localhost:8000/redoc (ReDoc)
echo.
echo ========================================================
echo.

REM Ask user if they want to continue with database setup
set /p continue="Do you want to seed initial data to databases? (y/n): "
if /i "%continue%"=="y" (
    echo.
    echo Optional: Seeding databases...
    echo Run these commands manually if needed:
    echo   python scripts/mongodb_seed.py
    echo   python scripts/neo4j_seed.py
)

echo.
echo Setup script completed. The virtual environment is ready to use.
pause
