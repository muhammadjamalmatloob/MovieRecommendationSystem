# NLP-Based Movie Recommendation and Sentiment Analysis System

## 📋 Table of Contents

- [Project Overview](#project-overview)
- [Key Features](#key-features)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Quick Start](#quick-start)
- [Directory Structure](#directory-structure)
- [Team](#team)
- [Documentation](#documentation)
- [Development Workflow](#development-workflow)

---

## 🎯 Project Overview

The **NLP-Based Movie Recommendation and Sentiment Analysis System** is an end-to-end platform that eliminates the user "cold-start" problem through intelligent preference profiling and delivers personalized content using hybrid recommendation algorithms. The system leverages advanced Natural Language Processing (NLP) to classify qualitative user reviews and community sentiment metrics.

### Academic Intent

This project satisfies strict course evaluation criteria from **Ms. Fiza Khalid**, ensuring:
- Clean architectural separation across isolated directory layers
- Polyglot database integration (PostgreSQL, MongoDB, Neo4j, Redis)
- Production-grade async/await patterns
- ML inference pipeline with Multinomial Naive Bayes
- Community intelligence analytics and sentiment visualization

---

## ✨ Key Features

### 1. **Onboarding Preference Profiling**
- Visual questionnaire capturing user genre trends
- Mathematical directional cosine similarity computation
- Cold-start problem elimination

### 2. **Hybrid Recommendation Matrix**
- Multi-row carousel layout ("For You", "Because You Watched", "Trending", "Friends Watching")
- Dynamic content generation via multi-hop social graph queries
- Real-time personalization engine

### 3. **Automated NLP Review Classification**
- Raw review text processing
- Multinomial Naive Bayes model with Laplace smoothing
- Positive/Negative sentiment determination
- Custom-trained pipeline

### 4. **State-Driven Interface Display**
- Exploration Mode: Carousels, sidebars, spotlight banners
- Intent Mode: Filtered search result layouts with clearing chips
- Smooth state transitions

### 5. **Community Intelligence Analytics**
- Sentiment metrics visualization ("87% Positive Sentiment")
- Text mining algorithms
- Public review analytics dashboard

---

## 🛠️ Technology Stack

### **Backend**
- **Framework**: FastAPI (Python 3.8+)
- **Server**: Uvicorn (ASGI)
- **Async**: SQLAlchemy AsyncSession, Motor, Neo4j async driver

### **Databases**
- **PostgreSQL**: User profiles, transactional history, movie metadata
- **MongoDB**: High-volume user comments, review text corpus
- **Neo4j**: Entity networks, social graphs, relationship mapping
- **Redis**: Session state, response caching, token blacklists

### **Frontend**
- **Framework**: React 19
- **Build Tool**: Vite
- **Styling**: Tailwind CSS
- **Icons**: Lucide React
- **Routing**: React Router v7
- **HTTP Client**: Axios

### **ML/NLP**
- **NLP**: NLTK with Vader Lexicon
- **Text Processing**: Custom preprocessing pipeline
- **Model**: Multinomial Naive Bayes with Laplace smoothing

### **Authentication & Security**
- **JWT**: Token-based authentication
- **Hashing**: Bcrypt password hashing
- **CORS**: Cross-origin resource sharing enabled
- **Environment**: python-dotenv for secure configuration

---

## 📂 Project Structure

```
MovieRecommendationSystem/
│
├── 📄 README.md                      ⭐ Project overview and structure (THIS FILE)
├── 📄 agents.md                      # Development team roles and context
├── 📄 hassan_commits.md              # Detailed commit log and changes
├── 📄 .env                           # Environment variables (create manually)
├── 📄 .gitignore                     # Git ignore patterns
│
├── 🔧 SETUP_GUIDE.md                 # Comprehensive setup automation guide
├── 🔧 setup-complete.bat             # Windows: Complete setup (Backend + Frontend)
├── 🔧 setup-backend.bat              # Windows: Backend only setup
├── 🔧 setup-frontend.bat             # Windows: Frontend only setup
├── 🔧 setup-complete.sh              # Linux/macOS: Complete setup
├── 🔧 setup-backend.sh               # Linux/macOS: Backend only setup
├── 🔧 setup-frontend.sh              # Linux/macOS: Frontend only setup
│
├── 📁 Backend/                       # FastAPI Backend Service
│   ├── 📄 README.md                  # Backend setup and API documentation
│   ├── 📄 requirements.txt           # Python dependencies
│   ├── 📄 main.py                    # FastAPI application entry point
│   ├── 📄 .env.example               # Example environment variables
│   ├── 📄 Installations.txt          # Installation notes
│   │
│   ├── 📁 database/                  # Database Connection Layer (DAL)
│   │   ├── pgsql_database.py         # PostgreSQL connection with SQLAlchemy
│   │   ├── mongodb_database.py       # MongoDB async connection via Motor
│   │   └── neo4j_database.py         # Neo4j graph driver initialization
│   │
│   ├── 📁 models/                    # Data Models and Schemas
│   │   ├── pgsql_models.py           # SQLAlchemy table definitions
│   │   │   ├── Users                 # User credentials and profiles
│   │   │   ├── Movies                # Movie metadata and ratings
│   │   │   ├── Genres                # Genre definitions
│   │   │   ├── MovieGenres           # Movie-genre relationships
│   │   │   └── UserWatchlists        # User watchlist tracking
│   │   ├── pgsql_schemas.py          # Pydantic validation schemas (PostgreSQL)
│   │   ├── mongo_schemas.py          # Pydantic validation schemas (MongoDB)
│   │   ├── neo4j_schemas.py          # Graph entity schemas
│   │   └── schemas.py                # Authentication schemas (JWT, tokens)
│   │
│   ├── 📁 routers/                   # API Endpoints (Presentation Layer)
│   │   ├── auth.py                   # Authentication routes
│   │   │   ├── POST /auth/           # User registration
│   │   │   └── POST /auth/token      # JWT token generation (login)
│   │   └── reviews.py                # Review management routes
│   │       ├── POST /reviews/create  # Create review with sentiment analysis
│   │       ├── PUT /reviews/edit/    # Edit existing review
│   │       ├── POST /reviews/like/   # Like a review
│   │       └── GET /reviews/movie/   # Fetch reviews for movie
│   │
│   ├── 📁 services/                  # Business Logic Layer (BLL)
│   │   └── sentiment_service.py      # NLP sentiment analysis service
│   │       ├── Vader lexicon integration
│   │       ├── Text preprocessing
│   │       └── Positive/Negative classification
│   │
│   ├── 📁 scripts/                   # Data Seeding and Utilities
│   │   ├── mongodb_seed.py           # Seed initial MongoDB data
│   │   └── neo4j_seed.py             # Seed initial Neo4j relationships
│   │
│   └── 📁 ml/                        # (Planned) Machine Learning Pipeline
│       ├── classifiers/              # Pickled model binaries
│       │   └── naive_bayes_model.pkl # Trained Multinomial Naive Bayes
│       └── training/                 # Training execution wrappers
│           └── train_model.py        # Model training script
│
│
├── 📁 Frontend/                      # React Frontend Application
│   ├── 📄 README.md                  # Frontend setup and development guide
│   ├── 📄 package.json               # Node.js dependencies and scripts
│   ├── 📄 package-lock.json          # Dependency lock file
│   ├── 📄 vite.config.js             # Vite build configuration
│   ├── 📄 tailwind.config.js         # (Planned) Tailwind CSS configuration
│   ├── 📄 eslint.config.js           # ESLint code quality rules
│   ├── 📄 index.html                 # HTML template entry point
│   ├── 📄 Installations.txt          # Installation notes
│   ├── 📄 .gitignore                 # Git ignore patterns
│   │
│   ├── 📁 public/                    # Static assets
│   │   └── (static images, favicon, etc.)
│   │
│   └── 📁 src/                       # React source code
│       ├── 📄 main.jsx               # React entry point
│       ├── 📄 App.jsx                # Root App component with routing
│       ├── 📄 App.css                # App-level global styles
│       ├── 📄 index.css              # Global CSS reset and Tailwind
│       │
│       ├── 📁 assets/                # Global styles and theme
│       │   ├── hero.png              # Hero banner image
│       │   ├── react.svg             # React logo
│       │   └── vite.svg              # Vite logo
│       │
│       ├── 📁 components/            # Reusable UI Components (Atomic Design)
│       │   ├── MovieCard.jsx         # Movie grid card with hover actions
│       │   ├── ReviewForm.jsx        # Review submission form component
│       │   ├── Navbar.jsx            # Sticky navigation bar
│       │   │
│       │   └── 📁 Signup/            # Signup Flow Components
│       │       ├── SigninPage.jsx    # Sign in entry page
│       │       ├── Signuppage.jsx    # Sign up main page
│       │       ├── Stepone.jsx       # Preference selection step 1
│       │       ├── Steptwo.jsx       # Preference selection step 2
│       │       ├── Stepthree.jsx     # Preference selection step 3
│       │       └── Signup.css        # Signup flow specific styles
│       │
│       ├── 📁 pages/                 # Full Page Layout Components
│       │   ├── Home.jsx              # Main dashboard (exploration mode)
│       │   │   ├── Multi-row carousels
│       │   │   ├── Spotlight banners
│       │   │   └── Sidebar recommendations
│       │   ├── MovieDetails.jsx      # Movie detail page
│       │   │   ├── Video player frame
│       │   │   ├── User analytics
│       │   │   ├── Review feed
│       │   │   └── Rating system
│       │   └── Profile.jsx           # User profile dashboard
│       │       ├── Viewing history
│       │       ├── Watchlist management
│       │       └── Friends panel
│       │
│       ├── 📁 services/              # API Client Services Layer
│       │   ├── api.js                # Shared Axios instance
│       │   │   └── Base URL: http://localhost:8000
│       │   ├── movieService.js       # Movie API endpoints wrapper
│       │   │   ├── getMovies()
│       │   │   ├── getMovieDetails()
│       │   │   └── getRecommendations()
│       │   └── reviewService.js      # Review API endpoints wrapper
│       │       ├── createReview()
│       │       ├── editReview()
│       │       ├── likeReview()
│       │       └── getMovieReviews()
│       │
│       └── 📁 hooks/                 # Custom React Hooks
│           ├── useAuth.js            # Authentication state management
│           ├── useMovies.js          # Movies data fetching logic
│           ├── useFetch.js           # Generic data fetching hook
│           └── useLocalStorage.js    # Persistent local storage hook
│
│
├── 📁 dataset/                       # Kaggle CSV Datasets (Large files)
│   ├── movies_metadata.csv           # Movie specifications (22K+ movies)
│   ├── credits.csv                   # Production and casting data
│   ├── keywords.csv                  # Movie keywords and genres
│   └── links_small.csv               # TMDB-IMDB ID mapping
│
└── 📁 .git/                          # Git version control
    └── (version history)

```

---

## 📊 Detailed Directory Breakdown

### **Backend Structure** (`/Backend`)

```
Backend/
├── database/                 # Database Connection Abstraction Layer
│   ├── pgsql_database.py     # SQLAlchemy engine & SessionLocal setup
│   ├── mongodb_database.py   # Motor async MongoDB client
│   └── neo4j_database.py     # Neo4j GraphDatabase driver initialization
│
├── models/                   # Data Entity Layer
│   ├── pgsql_models.py       # SQL table classes (ORM models)
│   ├── pgsql_schemas.py      # Request/response validation (Pydantic)
│   ├── mongo_schemas.py      # MongoDB document schemas
│   ├── neo4j_schemas.py      # Graph node/relationship schemas
│   └── schemas.py            # Shared auth/token schemas
│
├── routers/                  # API Endpoint Routes
│   ├── auth.py               # /auth/* endpoints (JWT, registration, login)
│   └── reviews.py            # /reviews/* endpoints (CRUD + sentiment)
│
├── services/                 # Pure Business Logic
│   └── sentiment_service.py  # NLTK-based sentiment analysis engine
│
├── scripts/                  # Data Utilities
│   ├── mongodb_seed.py       # Populate MongoDB with test data
│   └── neo4j_seed.py         # Create Neo4j relationships
│
├── main.py                   # FastAPI app entry point
├── requirements.txt          # pip freeze output (all dependencies)
├── README.md                 # Backend setup guide
└── .env.example              # Template environment variables
```

### **Frontend Structure** (`/Frontend/src`)

```
src/
├── components/               # Reusable UI Components
│   ├── MovieCard.jsx         # Atomic card component
│   ├── ReviewForm.jsx        # Review submission input
│   ├── Navbar.jsx            # Top navigation
│   └── Signup/               # Multi-step signup flow
│       ├── SigninPage.jsx    # Entry page
│       ├── Signuppage.jsx    # Credentials page
│       ├── Stepone.jsx       # Genre preferences
│       ├── Steptwo.jsx       # Actor preferences
│       ├── Stepthree.jsx     # Final preferences
│       └── Signup.css        # Signup-specific styles
│
├── pages/                    # Full Page Views
│   ├── Home.jsx              # Main dashboard
│   ├── MovieDetails.jsx      # Movie detail page
│   └── Profile.jsx           # User profile
│
├── services/                 # API Client Layer
│   ├── api.js                # Axios config (baseURL, headers)
│   ├── movieService.js       # GET /movies, POST /insert_movie, etc.
│   └── reviewService.js      # Review CRUD operations
│
├── hooks/                    # Custom React Hooks
│   └── (state management utilities)
│
├── assets/                   # Static images
│   ├── hero.png
│   ├── react.svg
│   └── vite.svg
│
├── App.jsx                   # Root component (React Router config)
├── main.jsx                  # React.createRoot entry
├── App.css                   # App-level styles
└── index.css                 # Global CSS + Tailwind imports
```

---

## 🚀 Quick Start

### **Prerequisites**

```bash
✓ Python 3.8+ installed
✓ Node.js 16+ and npm 8+ installed
✓ PostgreSQL, MongoDB, Neo4j running
✓ Git installed
```

### **Option 1: Automated Setup (Recommended)**

**Windows:**
```bash
cd MovieRecommendationSystem
setup-complete.bat
```

**Linux/macOS:**
```bash
cd MovieRecommendationSystem
chmod +x setup-complete.sh
./setup-complete.sh
```

### **Option 2: Manual Setup**

**Backend:**
```bash
cd Backend
python -m venv venv
venv\Scripts\activate          # Windows
source venv/bin/activate       # Linux/macOS
pip install -r requirements.txt
# CRITICAL: Copy .env to Backend folder before running
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**Frontend (in another terminal):**
```bash
cd Frontend
npm install
npm run dev
```

### **Access Points**

- Frontend: http://localhost:5173
- Backend Docs: http://localhost:8000/docs
- Backend ReDoc: http://localhost:8000/redoc

---

## 📚 Documentation

| Document | Purpose | Location |
|----------|---------|----------|
| **README.md** | Project overview (THIS FILE) | `/README.md` |
| **Backend/README.md** | Backend setup & API docs | `/Backend/README.md` |
| **Frontend/README.md** | Frontend dev guide | `/Frontend/README.md` |
| **SETUP_GUIDE.md** | Automation scripts guide | `/SETUP_GUIDE.md` |
| **agents.md** | Team roles & context | `/agents.md` |
| **hassan_commits.md** | Change log & commits | `/hassan_commits.md` |

---

## 👥 Team

| Role | Name |
|------|------|
| **Lead Frontend Developer** | Muhammad Jamal Matloob |
| **Frontend Developer** | Hassan Raza |
| **Team Member** | Muhammad Umair |
| **Team Member** | Affan Asim |

---

## 📋 Database Schema Overview

### **PostgreSQL** (Relational Data)
- `Users` — User credentials, profiles
- `Movies` — Movie metadata, ratings
- `Genres` — Movie categories
- `MovieGenres` — Movie-genre relationships
- `UserWatchlists` — User watchlist tracking

### **MongoDB** (Document Store)
- `reviews` — Raw user reviews with sentiment
- `user_preferences` — User preference profiles

### **Neo4j** (Graph Database)
- `User` — User nodes
- `Movie` — Movie nodes
- `Review` — Review nodes
- `WROTE` — User-Review edges
- `ABOUT_MOVIE` — Review-Movie edges
- `LIKED` — User-Review like edges
- `WATCHED` — User-Movie watch history

### **Redis** (Cache & Sessions)
- User session tokens
- API response caches
- Token blacklist (logout)

---

## 🔄 Development Workflow

### **1. First-Time Setup**
```bash
# Run automation script (see Quick Start)
# Create .env with database credentials
# Databases should be running
```

### **2. Daily Development**
```bash
# Terminal 1: Backend
cd Backend && source venv/bin/activate && uvicorn main:app --reload

# Terminal 2: Frontend
cd Frontend && npm run dev
```

### **3. Making Changes**

**Backend**:
- Add routes in `Backend/routers/`
- Add business logic in `Backend/services/`
- Update models in `Backend/models/`

**Frontend**:
- Create components in `Frontend/src/components/`
- Add pages in `Frontend/src/pages/`
- Use services for API calls (never direct axios in components!)

### **4. Building for Production**

**Backend**:
```bash
# Remove --reload flag
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4  # Production deployment
```

**Frontend**:
```bash
npm run build
# dist/ folder ready for deployment
```

---

## 🔐 Environment Configuration

Create `.env` in project root:

```env
# PostgreSQL
URL_DATABASE=postgresql://user:password@localhost:5432/movie_db

# MongoDB
MONGO_URI=mongodb://localhost:27017/
MONGO_DB_NAME=movie_db

# Neo4j
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_password

# JWT
SECRET_KEY=your_secret_key_here
ALGORITHM=HS256
```

---

## 📦 Key Dependencies

### Backend (`requirements.txt`)
```
fastapi==0.104.1
uvicorn==0.24.0
sqlalchemy==2.0.23
psycopg2-binary==2.9.9
pymongo==4.6.0
neo4j==5.14.1
nltk==3.8.1
pydantic==2.5.0
```

### Frontend (`package.json`)
```
react@^19.2.6
react-router-dom@^7.15.1
axios@^1.6.5
tailwindcss@^3.4.1
lucide-react@^0.263.1
```

---

## 🐛 Troubleshooting

### Backend Won't Start
```bash
# Check Python version
python --version

# Verify virtual environment is activated
# Check database credentials in .env
# Ensure PostgreSQL, MongoDB, Neo4j are running
```

### Frontend Won't Load
```bash
# Clear node_modules
rm -rf node_modules package-lock.json

# Reinstall
npm install

# Restart dev server
npm run dev
```

### Database Connection Fails
```bash
# Verify services are running
# PostgreSQL: psql -U username -d movie_db
# MongoDB: mongo
# Neo4j: Check http://localhost:7474
```

---

## 📈 Project Milestones

| Phase | Status | Tasks |
|-------|--------|-------|
| **Infrastructure** | ✅ Complete | Setup scripts, dependencies, docs |
| **Backend APIs** | 🔄 In Progress | Auth, movies, reviews, recommendations |
| **Frontend UI** | 🔄 In Progress | Components, pages, styling |
| **NLP Pipeline** | ⏳ Planned | Sentiment analysis, training |
| **Testing** | ⏳ Planned | Unit tests, integration tests |
| **Deployment** | ⏳ Planned | Docker, cloud hosting |

---

## 📝 Useful Commands

```bash
# Setup
setup-complete.bat              # Windows: Complete setup
./setup-complete.sh             # Linux/macOS: Complete setup

# Backend
python -m venv venv             # Create virtual environment
pip install -r requirements.txt # Install backend dependencies
uvicorn main:app --reload   # Start backend server (CRITICAL: NOT 'app.main:app')

# Frontend
npm install                     # Install dependencies
npm run dev                     # Start dev server
npm run build                   # Build for production
npm run lint                    # Check code quality

# Utilities
python scripts/mongodb_seed.py  # Seed MongoDB
python scripts/neo4j_seed.py    # Seed Neo4j
```

---

## 📖 References

- [Backend Setup Guide](./Backend/README.md)
- [Frontend Setup Guide](./Frontend/README.md)
- [Automation Scripts Guide](./SETUP_GUIDE.md)
- [Commit Log](./hassan_commits.md)
- [Team Context](./agents.md)

---

## 📄 Academic Documentation

- Architecture Blueprint: `ArchitecturalDesign&ImplementationBlueprints.docx`
- Project Proposal: `AI_Project_Proposal (1).docx`
- Implementation Report: `AI_Project_Report3.docx`
- AI Keywords: `AI_Keywords.docx`

---

## 📞 Support

For questions or issues:
1. Check relevant README files (Backend/Frontend)
2. Review SETUP_GUIDE.md troubleshooting section
3. Check commit log in hassan_commits.md
4. Contact team lead: Muhammad Jamal Matloob

---

## 📄 License

Academic Project - University of Engineering and Technology (UET), Lahore

---

<div align="center">

**Last Updated**: May 30, 2026  
**Version**: 1.0  
**Status**: Active Development

Built with ❤️ by the Development Team

</div>
