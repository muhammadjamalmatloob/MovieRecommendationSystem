#!/bin/bash

########################################################
# Movie Recommendation System - Complete Setup
########################################################
# This script automates the complete project setup
# for both Backend and Frontend on Unix/Linux and macOS
########################################################

set -e  # Exit on error

cd "$(dirname "$0")"

echo ""
echo "========================================================"
echo "  Movie Recommendation System - Complete Setup"
echo "========================================================"
echo ""
echo "This script will set up both Backend and Frontend"
echo ""
echo "Prerequisites:"
echo "  - Python 3.8+ must be installed"
echo "  - Node.js 16+ and npm must be installed"
echo ""

read -p "Press Enter to continue..." -r

# Setup Backend
echo ""
echo "========================================================"
echo "  Setting up Backend..."
echo "========================================================"
bash setup-backend.sh
if [ $? -ne 0 ]; then
    echo "ERROR: Backend setup failed"
    exit 1
fi

# Setup Frontend
echo ""
echo "========================================================"
echo "  Setting up Frontend..."
echo "========================================================"
bash setup-frontend.sh
if [ $? -ne 0 ]; then
    echo "ERROR: Frontend setup failed"
    exit 1
fi

echo ""
echo "========================================================"
echo "  Complete Setup Finished Successfully!"
echo "========================================================"
echo ""
echo "CRITICAL NEXT STEPS:"
echo ""
echo "1. CREATE .env FILE in project root directory with:"
echo "   URL_DATABASE=postgresql://username:1234567890-=@localhost:5432/movie_db"
echo "   MONGO_URI=mongodb://localhost:27017/"
echo "   MONGO_DB_NAME=movie_db"
echo "   NEO4J_URI=bolt://localhost:7687"
echo "   NEO4J_USER=neo4j"
echo "   NEO4J_PASSWORD=1234567890-="
echo ""
echo "2. COPY .env TO Backend/ FOLDER (CRITICAL):"
echo "   - Copy the .env file into Backend/ directory"
echo "   - FastAPI runs from Backend/ and needs .env locally"
echo ""
echo "3. Start Backend (Terminal 1):"
echo "   cd Backend"
echo "   source venv/bin/activate"
echo "   uvicorn main:app --reload --host 0.0.0.0 --port 8000"
echo ""
echo "4. Start Frontend (Terminal 2):"
echo "   cd Frontend"
echo "   npm run dev"
echo ""
echo "ACCESS POINTS:"
echo "   Frontend: http://localhost:5173"
echo "   Backend:  http://localhost:8000/docs"
echo ""
echo "========================================================"
echo ""
