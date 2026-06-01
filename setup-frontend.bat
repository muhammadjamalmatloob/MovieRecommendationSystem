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
node --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Node.js is not installed or not in PATH
    echo Please install Node.js 16+ from https://nodejs.org
    pause
    exit /b 1
)

echo [1/3] Node.js version check: OK
node --version

REM Check if npm is installed
npm --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: npm is not installed or not in PATH
    pause
    exit /b 1
)

echo npm version:
npm --version
echo.

REM Navigate to Frontend directory (CASE SENSITIVE: Frontend not frontend)
cd Frontend
if errorlevel 1 (
    echo ERROR: Could not navigate to Frontend directory
    pause
    exit /b 1
)

echo [2/3] Cleaning previous installations...
if exist node_modules (
    echo Removing existing node_modules...
    rmdir /s /q node_modules >nul 2>&1
)
if exist package-lock.json (
    echo Removing package-lock.json...
    del package-lock.json >nul 2>&1
)
echo.

REM Install dependencies
echo [3/3] Installing dependencies from package.json...
call npm install
if errorlevel 1 (
    echo ERROR: Failed to install npm dependencies
    pause
    exit /b 1
)
echo Dependencies installed successfully
echo.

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
