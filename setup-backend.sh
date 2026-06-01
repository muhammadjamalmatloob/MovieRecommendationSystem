#!/bin/bash

########################################################
# Movie Recommendation System - Backend Setup Script
########################################################
# This script automates the backend setup process
# for Unix/Linux and macOS systems
########################################################

set -e  # Exit on error

cd "$(dirname "$0")"

echo ""
echo "========================================================"
echo "  Movie Recommendation System - Backend Setup"
echo "========================================================"
echo ""

# ========================================================
# Python Discovery Matrix
# Searches for Python 3.11, 3.12, or 3.13 in order:
#   1. python3 in PATH
#   2. python3.13 / python3.12 explicit binaries
#   3. Common alternative install paths
# ========================================================
PYTHON_CMD=""

# Step A & B: Probe candidate binaries in order of preference
for cmd in python3 python3.13 python3.12 python3.11; do
    if command -v "$cmd" &> /dev/null; then
        VERSION=$("$cmd" --version 2>&1 | cut -d' ' -f2)
        MAJOR=$(echo "$VERSION" | cut -d. -f1)
        MINOR=$(echo "$VERSION" | cut -d. -f2)
        if [ "$MAJOR" -eq 3 ] && [ "$MINOR" -ge 11 ] && [ "$MINOR" -le 13 ]; then
            PYTHON_CMD="$cmd"
            break
        fi
    fi
done

# Step C: Probe common alternative install locations (Linux/macOS)
if [ -z "$PYTHON_CMD" ]; then
    for path in \
        "/usr/bin/python3.13" \
        "/usr/bin/python3.12" \
        "/usr/bin/python3.11" \
        "/usr/local/bin/python3.13" \
        "/usr/local/bin/python3.12" \
        "/usr/local/bin/python3.11" \
        "/opt/homebrew/bin/python3.13" \
        "/opt/homebrew/bin/python3.12" \
        "/opt/homebrew/bin/python3.11"; do
        if [ -x "$path" ]; then
            VERSION=$("$path" --version 2>&1 | cut -d' ' -f2)
            MAJOR=$(echo "$VERSION" | cut -d. -f1)
            MINOR=$(echo "$VERSION" | cut -d. -f2)
            if [ "$MAJOR" -eq 3 ] && [ "$MINOR" -ge 11 ] && [ "$MINOR" -le 13 ]; then
                PYTHON_CMD="$path"
                break
            fi
        fi
    done
fi

# Step D: If all discovery checks failed, show error
if [ -z "$PYTHON_CMD" ]; then
    echo ""
    echo "========================================================"
    echo "  ERROR: No compatible Python version found"
    echo "========================================================"
    echo ""
    echo "This project requires Python 3.11, 3.12, or 3.13."
    echo ""
    echo "Please install one of these versions from:"
    echo "  https://www.python.org/downloads/"
    echo ""
    echo "If you have a compatible Python installed at a custom"
    echo "location, edit this script and set PYTHON_CMD manually"
    echo "to the full path of your python executable."
    exit 1
fi

echo "[1/4] Python version check: OK"
$PYTHON_CMD --version
echo ""

# Navigate to Backend directory (CASE SENSITIVE: Backend not backend)
if [ ! -d "Backend" ]; then
    echo "ERROR: Backend directory not found"
    exit 1
fi

cd Backend

echo "[2/4] Creating virtual environment..."
if [ -d "venv" ]; then
    echo "Virtual environment already exists. Skipping creation."
else
    $PYTHON_CMD -m venv venv
    echo "Virtual environment created successfully"
fi
echo ""

# Activate virtual environment
echo "[3/4] Activating virtual environment..."
source venv/bin/activate
echo "Virtual environment activated"
echo ""

# Install dependencies
echo "[4/4] Installing dependencies from requirements.txt..."
pip install --upgrade pip
pip install -r requirements.txt
echo "Dependencies installed successfully"
echo ""

echo "========================================================"
echo "  Backend Setup Complete!"
echo "========================================================"
echo ""
echo "NEXT STEPS:"
echo "1. Create a .env file in the root project directory"
echo "   AND copy it to the Backend/ folder"
echo "   (FastAPI runs from Backend/ and needs .env locally)"
echo ""
echo "2. Configure your environment variables in .env:"
echo "   URL_DATABASE=postgresql://username:1234567890-=@localhost:5432/movie_db"
echo "   MONGO_URI=mongodb://localhost:27017/"
echo "   MONGO_DB_NAME=movie_db"
echo "   NEO4J_URI=bolt://localhost:7687"
echo "   NEO4J_USER=neo4j"
echo "   NEO4J_PASSWORD=1234567890-="
echo ""
echo "3. Start the backend server by running:"
echo "   cd Backend"
echo "   source venv/bin/activate"
echo "   uvicorn main:app --reload --host 0.0.0.0 --port 8000"
echo ""
echo "   NOTE: Command is 'uvicorn main:app' NOT 'uvicorn app.main:app'"
echo "         (main.py is in Backend/ root, not Backend/app/)"
echo ""
echo "4. Access API documentation at:"
echo "   http://localhost:8000/docs (Swagger UI)"
echo "   http://localhost:8000/redoc (ReDoc)"
echo ""
echo "========================================================"
echo ""

# Ask user if they want to continue with database setup
read -p "Do you want to seed initial data to databases? (y/n): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo ""
    echo "Optional: Seeding databases..."
    echo "Run these commands manually if needed:"
    echo "  python scripts/mongodb_seed.py"
    echo "  python scripts/neo4j_seed.py"
fi

echo ""
echo "Setup script completed. The virtual environment is ready to use."
