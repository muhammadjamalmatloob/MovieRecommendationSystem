#!/bin/bash

########################################################
# Movie Recommendation System - Frontend Setup Script
########################################################
# This script automates the frontend setup process
# for Unix/Linux and macOS systems
########################################################

set -e  # Exit on error

cd "$(dirname "$0")"

echo ""
echo "========================================================"
echo "  Movie Recommendation System - Frontend Setup"
echo "========================================================"
echo ""

# Check if Node.js is installed
if ! command -v node &> /dev/null; then
    echo "ERROR: Node.js is not installed or not in PATH"
    echo "Please install Node.js 16+ from https://nodejs.org"
    exit 1
fi

echo "[1/3] Node.js version check: OK"
node --version

# Check if npm is installed
if ! command -v npm &> /dev/null; then
    echo "ERROR: npm is not installed or not in PATH"
    exit 1
fi

echo "npm version:"
npm --version
echo ""

# Navigate to Frontend directory (CASE SENSITIVE: Frontend not frontend)
if [ ! -d "Frontend" ]; then
    echo "ERROR: Frontend directory not found"
    exit 1
fi

cd Frontend

echo "[2/3] Cleaning previous installations..."
if [ -d "node_modules" ]; then
    echo "Removing existing node_modules..."
    rm -rf node_modules
fi
if [ -f "package-lock.json" ]; then
    echo "Removing package-lock.json..."
    rm package-lock.json
fi
echo ""

# Install dependencies
echo "[3/3] Installing dependencies from package.json..."
npm install
echo "Dependencies installed successfully"
echo ""

echo "========================================================"
echo "  Frontend Setup Complete!"
echo "========================================================"
echo ""
echo "NEXT STEPS:"
echo "1. Ensure the backend server is running:"
echo "   http://localhost:8000"
echo ""
echo "2. Start the frontend development server:"
echo "   cd Frontend"
echo "   npm run dev"
echo ""
echo "3. The application will be available at:"
echo "   http://localhost:5173"
echo ""
echo "AVAILABLE NPM SCRIPTS:"
echo "  npm run dev       - Start development server with HMR"
echo "  npm run build     - Build production bundle"
echo "  npm run preview   - Preview production build locally"
echo "  npm run lint      - Check code quality"
echo "  npm run lint --fix - Fix linting issues automatically"
echo ""
echo "========================================================"
echo ""
