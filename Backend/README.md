# Movie Recommendation System - Backend

A FastAPI-based backend service for the NLP-Based Movie Recommendation and Sentiment Analysis System. This service provides authentication, movie management, review processing, and sentiment analysis capabilities.

## Technology Stack

- **Framework**: FastAPI (Python)
- **Server**: Uvicorn (ASGI)
- **Databases**:
  - PostgreSQL (User data, movies, watchlists)
  - MongoDB (Reviews, comments)
  - Neo4j (Social graphs, relationships)
- **Authentication**: JWT with OAuth2
- **NLP**: NLTK for sentiment analysis
- **Async Support**: SQLAlchemy AsyncSession, Motor, Neo4j async driver

## Prerequisites

Before running the backend, ensure you have:

- **Python 3.8+** installed
- **PostgreSQL** running and accessible
- **MongoDB** running and accessible
- **Neo4j** running and accessible
- **pip** package manager

## Initial Setup (First Time)

### Step 1: Create Virtual Environment

```bash
# Create a virtual environment
python -m venv venv

# Activate the virtual environment
# On Windows:
venv\Scripts\activate

# On macOS/Linux:
source venv/bin/activate
```

### Step 2: Install Dependencies

```bash
# Install all required packages
pip install -r requirements.txt
```

### Step 3: Configure Environment Variables

Create a `.env` file in the **PROJECT ROOT** directory. Then **copy it to the Backend/ folder** as well.

**WHY BOTH LOCATIONS?**
- Environment config is shared across the project (root location)
- FastAPI runs from `Backend/` directory and needs local .env access
- When you `cd Backend && uvicorn main:app`, Python initializes from Backend/
- It cannot find .env in parent directory reliably

**.env content for project root:**
```env
# PostgreSQL Configuration
URL_DATABASE=postgresql://username:password@localhost:5432/movie_db

# MongoDB Configuration
MONGO_URI=mongodb://localhost:27017/
MONGO_DB_NAME=movie_db

# Neo4j Configuration
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_neo4j_password

# JWT Configuration
SECRET_KEY=qwertyuiop1234567890
ALGORITHM=HS256
```

**Then copy to Backend:**
```bash
cp .env Backend/.env          # Linux/macOS
copy .env Backend\.env        # Windows
```

### Step 4: Initialize Databases

#### PostgreSQL Setup

```bash
# The tables are automatically created when the server starts
# The app uses SQLAlchemy ORM with the Base.metadata.create_all() pattern
# No manual migration needed for initial setup
```

#### MongoDB Setup (Optional)

```bash
# Seed sample data into MongoDB (if dataset is available)
python scripts/mongodb_seed.py
```

#### Neo4j Setup (Optional)

```bash
# Seed sample relationship data into Neo4j (if dataset is available)
python scripts/neo4j_seed.py
```

### Step 5: Run the Server for the First Time

```bash
# Start the FastAPI development server
# CRITICAL: Command is 'uvicorn main:app' NOT 'uvicorn app.main:app'
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**Expected Output:**
```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete
```

The API will be available at: `http://localhost:8000`

**COMMAND EXPLANATION:**
- `main:app` → Load `main.py` file, access `app` FastAPI instance
- `--reload` → Auto-restart on code changes (development only)
- `--host 0.0.0.0` → Listen on all network interfaces
- `--port 8000` → Run on port 8000

**CRITICAL NOTE - Why NOT `uvicorn app.main:app`?**

Our actual file structure is:
```
Backend/
├── main.py                    ← FastAPI app is HERE
├── database/
├── models/
├── routers/
└── services/
```

We do NOT have a `Backend/app/` directory. The command `uvicorn app.main:app` would try to find `Backend/app/main.py` which doesn't exist and will crash with:
```
ModuleNotFoundError: No module named 'app'
```

Use: `uvicorn main:app --reload` ✅

## Running the Server Subsequently

### After Initial Setup

Simply activate the virtual environment and run the server:

```bash
# Activate virtual environment (if not already active)
# On Windows:
venv\Scripts\activate

# On macOS/Linux:
source venv/bin/activate

# Start the server
# CRITICAL: Command is 'uvicorn main:app' NOT 'uvicorn app.main:app'
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The server will be available at: `http://localhost:8000`

**CRITICAL: Ensure .env exists in Backend/ folder before starting!**

# Remove --reload and add workers for production load
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4

## API Documentation

Once the server is running, access the interactive API documentation:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Project Structure

```
MovieRecommendationSystem/
├── .env                   # Environment variables (create in root directory)
├── Backend/
│   ├── app/
│   │   ├── database/          # Database connection modules
│   │   │   ├── pgsql_database.py
│   │   │   ├── mongodb_database.py
│   │   │   └── neo4j_database.py
│   │   ├── models/            # Data models and schemas
│   │   │   ├── pgsql_models.py
│   │   │   ├── pgsql_schemas.py
│   │   │   ├── mongo_schemas.py
│   │   │   └── neo4j_schemas.py
│   │   ├── routers/           # API endpoints
│   │   │   ├── auth.py        # Authentication routes
│   │   │   └── reviews.py     # Review management routes
│   │   ├── services/          # Business logic
│   │   │   └── sentiment_service.py
│   │   ├── scripts/           # Data seeding scripts
│   │   │   ├── mongodb_seed.py
│   │   │   └── neo4j_seed.py
│   │   └── main.py            # FastAPI application entry point
│   ├── requirements.txt       # Python dependencies
│   └── README.md             # Backend documentation
└── Frontend/
    └── ...
```

## Available API Endpoints

### Authentication

- `POST /auth/` — Register a new user
- `POST /auth/token` — Login and get JWT token

### Movies

- `GET /` — Get current user info
- `POST /insert_movie` — Add a new movie (Admin only)
- `GET /get_movie/{title}` — Fetch movie details

### Reviews

- `POST /reviews/create` — Create a new review
- `PUT /reviews/edit/{review_id}` — Edit an existing review
- `POST /reviews/like/{review_id}` — Like a review
- `GET /reviews/movie/{movie_id}` — Get all reviews for a movie

## Troubleshooting

### Issue: "ModuleNotFoundError: No module named 'fastapi'"

**Solution**: Make sure your virtual environment is activated and dependencies are installed:
```bash
pip install -r requirements.txt
```

### Issue: "ConnectionRefusedError: Connection refused (PostgreSQL/MongoDB/Neo4j)"

**Solution**: Verify that your database services are running and connection details in `.env` are correct.

### Issue: "NEO4J_PASSWORD environment variable is missing"

**Solution**: Ensure your `.env` file contains the `NEO4J_PASSWORD` variable with the correct password. Place .env in both root and Backend/ folders.

### Issue: "CORS errors when connecting from frontend"

**Solution**: The CORS middleware is already configured in `main.py` to allow:
- http://localhost:5173 (Vite dev server)
- http://localhost:5174 (Alternative port)

If using a different frontend URL, add it to the `allow_origins` list in `app/main.py`.

## Development Notes

- The server uses **async/await** patterns for non-blocking database operations
- Sentiment analysis is performed using NLTK's Vader Lexicon
- JWT tokens are valid for 20 minutes (configurable in auth.py)
- All endpoints require authentication except registration and token endpoints

## Common Commands

```bash
# Install a new package
pip install package_name

# Add it to requirements.txt
pip freeze > requirements.txt

# Run tests (if test suite exists)
pytest

# Format code
black app/

# Check code style
flake8 app/
```

## Support

For issues or questions related to this backend service, please contact the development team or refer to the project documentation in `ArchitecturalDesign&ImplementationBlueprints.docx`.
