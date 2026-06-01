@echo off
REM ========================================================
REM Movie Recommendation System - Frontend Setup Script
REM ========================================================
REM This script automates the frontend setup process
REM It installs Node.js dependencies and prepares the dev environment
REM ========================================================

setlocal enabledelayedexpansion
cd /d "%~dp0"

echo.
echo ========================================================
echo  Movie Recommendation System - Frontend Setup
echo ========================================================
echo.

REM Check if Node.js is installed
echo [1/3] Checking Node.js...
node --version
if errorlevel 1 (
    echo ERROR: Node.js is not installed or not in PATH
    echo Please install Node.js 16+ from https://nodejs.org
    pause
    exit /b 1
)
echo.

REM Check if npm is installed
echo [2/3] Checking npm...
npm --version
if errorlevel 1 (
    echo ERROR: npm is not installed or not in PATH
    pause
    exit /b 1
)
echo.

REM Navigate to Frontend directory (CASE SENSITIVE: Frontend not frontend)
echo [3/3] Setting up Frontend directory...
cd Frontend
if errorlevel 1 (
    echo ERROR: Could not navigate to Frontend directory
    pause
    exit /b 1
)
echo.

echo Cleaning previous installations...
if exist node_modules (
    echo Removing node_modules (this may take a moment)...
    rmdir /s /q node_modules
    echo ✓ Cleaned node_modules
)
if exist package-lock.json (
    echo Removing package-lock.json...
    del package-lock.json
    echo ✓ Cleaned package-lock.json
)
echo.

REM Install dependencies
echo Installing npm dependencies...
echo Please wait, this may take 2-5 minutes...
echo.
npm install
if errorlevel 1 (
    echo.
    echo ERROR: Failed to install npm dependencies
    echo Try running: npm cache clean --force
    pause
    exit /b 1
)
echo.
echo ✓ Dependencies installed successfully!

echo ========================================================
echo  Frontend Setup Complete!
echo ========================================================
echo.
echo NEXT STEPS:
echo 1. Ensure the backend server is running:
echo    http://localhost:8000
echo.
echo 2. Start the frontend development server:
echo    cd Frontend
echo    npm run dev
echo.
echo 3. The application will be available at:
echo    http://localhost:5173
echo.
echo AVAILABLE NPM SCRIPTS:
echo   npm run dev       - Start development server with HMR
echo   npm run build     - Build production bundle
echo   npm run preview   - Preview production build locally
echo   npm run lint      - Check code quality
echo   npm run lint --fix - Fix linting issues automatically
echo.
echo ========================================================
echo.
pause
