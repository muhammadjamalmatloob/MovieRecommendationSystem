# 🚀 Complete Setup Guide - Movie Recommendation System

A comprehensive guide to automated and manual setup of the NLP-Based Movie Recommendation and Sentiment Analysis System.

## 📋 Table of Contents

1. [Scripts Overview](#scripts-overview)
2. [Pre-requisites](#pre-requisites-checklist)
3. [Step-by-Step First-Time Setup](#step-by-step-first-time-setup)
4. [Windows Setup Instructions](#windows-setup-instructions)
5. [Linux/macOS Setup Instructions](#linux-macos-setup-instructions)
6. [Manual Setup (No Scripts)](#manual-setup-no-scripts)
7. [Post-Setup Verification](#post-setup-verification)
8. [Troubleshooting](#troubleshooting)

---

## Scripts Overview

Six automation scripts have been created to streamline project initialization:

### Windows Scripts (.bat)

| Script | Purpose |
|--------|---------|
| `setup-complete.bat` | 🟢 **Start here**: Sets up both Backend & Frontend |
| `setup-backend.bat` | Backend only (Python venv + dependencies) |
| `setup-frontend.bat` | Frontend only (npm install) |

### Linux/macOS Scripts (.sh)

| Script | Purpose |
|--------|---------|
| `setup-complete.sh` | 🟢 **Start here**: Sets up both Backend & Frontend |
| `setup-backend.sh` | Backend only (Python venv + dependencies) |
| `setup-frontend.sh` | Frontend only (npm install) |

---

## Pre-requisites Checklist

**Before running ANY setup script, verify:**

### ✅ System Requirements

```bash
# Python 3.8+ installed
python --version        # Windows/macOS
python3 --version       # Linux

# Node.js 16+ and npm 8+ installed
node --version
npm --version
```

### ✅ Database Services Running

Ensure all three databases are accessible:

| Database | Default Port | Command |
|----------|--------------|---------|
| PostgreSQL | 5432 | `psql -U username -d movie_db` |
| MongoDB | 27017 | `mongosh` or `mongo` |
| Neo4j | 7687 | Check http://localhost:7474 |

### ✅ Git (Optional but Recommended)

```bash
git --version
```

---

## Step-by-Step First-Time Setup

### **STEP 1: Navigate to Project Directory**

```bash
cd MovieRecommendationSystem
```

Verify directory structure:
```bash
# Windows
dir Backend Frontend

# Linux/macOS
ls Backend Frontend
```

### **STEP 2: Create Environment Variables File**

Create `.env` file in **PROJECT ROOT** (the MovieRecommendationSystem directory):

**File: `.env`** (at project root)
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

**Replace placeholder values:**
- `username` / `password` → PostgreSQL credentials
- `your_neo4j_password` → Neo4j password
- `localhost:5432` → Your PostgreSQL server

### **STEP 3: Run Complete Setup Script**

#### **Windows Users:**
```batch
setup-complete.bat
```

#### **Linux/macOS Users:**
```bash
chmod +x setup-complete.sh
./setup-complete.sh
```

**Script does:**
- ✅ Verifies Python and Node.js versions
- ✅ Creates Python virtual environment in Backend/
- ✅ Installs Backend dependencies (pip)
- ✅ Installs Frontend dependencies (npm)
- ✅ **CRITICAL**: Displays instructions for .env placement

### **STEP 4: COPY .env to Backend Folder** ⚠️ CRITICAL

**This is why your backend won't start if skipped!**

After setup script completes, **copy .env to Backend/ folder**:

#### **Windows:**
```batch
copy .env Backend\.env
```

#### **Linux/macOS:**
```bash
cp .env Backend/.env
```

**Verify both files exist:**
```bash
# Windows
dir .env
dir Backend\.env

# Linux/macOS
ls -la .env
ls -la Backend/.env
```

### **STEP 5: Start Backend Server**

```bash
# Navigate to Backend directory
cd Backend

# Activate virtual environment
# Windows:
venv\Scripts\activate

# Linux/macOS:
source venv/bin/activate

# Start server with CORRECT COMMAND
# CRITICAL: Command is 'uvicorn main:app' NOT 'uvicorn app.main:app'
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**Expected output:**
```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete
```

**If you see: `ModuleNotFoundError: No module named 'app'`**
→ You used the WRONG command. Use: `uvicorn main:app --reload` ✅

### **STEP 6: Start Frontend Server** (in NEW terminal)

```bash
# Navigate to Frontend directory (from project root)
cd Frontend

# Start development server
npm run dev
```

**Expected output:**
```
VITE v4.x.x  ready in 123 ms

➜  Local:   http://localhost:5173/
```

### **STEP 7: Access the Application**

| Service | URL | Purpose |
|---------|-----|---------|
| Frontend | http://localhost:5173 | Main application UI |
| Backend API Docs | http://localhost:8000/docs | Interactive API documentation |
| Backend ReDoc | http://localhost:8000/redoc | Alternative API documentation |

---

## Windows Setup Instructions

### Complete Setup (Recommended)

```batch
# From project root
setup-complete.bat
```

### Backend Only

```batch
# From project root
setup-backend.bat
```

### Frontend Only

```batch
# From project root
setup-frontend.bat
```

### Manual Setup (No Scripts)

```batch
# Backend setup
cd Backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt

# Frontend setup (new terminal)
cd Frontend
npm install
```

---

## Linux/macOS Setup Instructions

### Make Scripts Executable

```bash
chmod +x setup-complete.sh
chmod +x setup-backend.sh
chmod +x setup-frontend.sh
```

### Complete Setup (Recommended)

```bash
./setup-complete.sh
```

### Backend Only

```bash
./setup-backend.sh
```

### Frontend Only

```bash
./setup-frontend.sh
```

### Manual Setup (No Scripts)

```bash
# Backend setup
cd Backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Frontend setup (new terminal)
cd Frontend
npm install
```

---

## Manual Setup (No Scripts)

### Backend Setup

```bash
# Navigate to Backend
cd Backend

# Create Python virtual environment
python -m venv venv          # Windows
python3 -m venv venv         # Linux/macOS

# Activate virtual environment
venv\Scripts\activate        # Windows
source venv/bin/activate     # Linux/macOS

# Install dependencies
pip install -r requirements.txt

# Verify installation
pip list
```

### Frontend Setup

```bash
# Navigate to Frontend
cd Frontend

# Install dependencies
npm install

# Verify installation
npm list
```

### Copy Environment File

```bash
# From project root, copy .env to Backend/
copy .env Backend\.env       # Windows
cp .env Backend/.env         # Linux/macOS
```

---

## Post-Setup Verification

### Verify Backend

```bash
# From Backend directory (with venv activated)
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# In browser, visit: http://localhost:8000/docs
# You should see the interactive API documentation
```

### Verify Frontend

```bash
# From Frontend directory
npm run dev

# In browser, visit: http://localhost:5173
# You should see the React application loading
```

### Verify Database Connections

Once backend is running, check:

```bash
# Visit http://localhost:8000/docs and run a test endpoint
# Or check the backend logs for connection messages
```

---

## Troubleshooting

### ❌ Backend Won't Start: "ModuleNotFoundError: No module named 'app'"

**Error:**
```
ModuleNotFoundError: No module named 'app'
```

**Root Cause:**
You used the WRONG uvicorn command. Our structure is:
```
Backend/
├── main.py                ← HERE (not app/main.py)
├── database/
├── models/
└── routers/
```

**Solution:**
```bash
# WRONG ❌
uvicorn app.main:app --reload

# CORRECT ✅
uvicorn main:app --reload
```

### ❌ Backend Won't Connect: "Cannot load environment variables"

**Error:**
```
KeyError: NEO4J_PASSWORD
EnvironmentError: DATABASE URL not set
```

**Root Cause:**
The `.env` file is in project root but FastAPI runs from Backend/ directory.

**Solution - Two-Part:**

**Part 1: Verify .env in project root**
```bash
# From project root, should exist
.env
```

**Part 2: COPY .env to Backend/**
```bash
# Windows
copy .env Backend\.env

# Linux/macOS
cp .env Backend/.env
```

**Verify both files exist:**
```bash
# Windows
dir .env
dir Backend\.env

# Linux/macOS
ls -la .env
ls -la Backend/.env
```

**Restart backend after copying:**
```bash
# From Backend/ (with venv activated)
uvicorn main:app --reload
```

### ❌ Frontend Won't Load CSS: "Tailwind classes not showing"

**Symptoms:**
- Buttons are unstyled
- No colors or spacing applied
- Classes like `bg-blue-500` don't work

**Solution - Verify Tailwind CSS v3:**

**Check package.json has v3:**
```json
"tailwindcss": "^3.4.1"    ✅ CORRECT
"tailwindcss": "^4.0.0"    ❌ WRONG (we use v3)
```

**Verify tailwind.config.js exists at Frontend/ root:**
```bash
ls Frontend/tailwind.config.js
```

**If missing, create it:**
```bash
touch Frontend/tailwind.config.js    # Linux/macOS
cd Frontend && type nul > tailwind.config.js  # Windows
```

**Content must include:**
```javascript
module.exports = {
  content: [
    "./index.html",
    "./src/**/*.{js,jsx}",
  ],
  theme: { extend: {} },
  plugins: [],
}
```

**Verify index.css has Tailwind directives:**
```css
@tailwind base;
@tailwind components;
@tailwind utilities;
```

**Clear cache and restart:**
```bash
npm run dev
```

### ❌ Python Virtual Environment Not Activating

**Symptoms:**
- (venv) prefix doesn't appear in terminal
- Python packages not found

**Solution:**

**Windows:**
```batch
# Use this path exactly
venv\Scripts\activate

# If still doesn't work, try:
venv\Scripts\activate.bat
```

**Linux/macOS:**
```bash
source venv/bin/activate

# If still doesn't work, verify file exists:
ls -la venv/bin/activate
```

### ❌ Port Already in Use

**Error:**
```
OSError: [Errno 48] Address already in use
```

**Solution:**

**Kill existing process:**

**Windows:**
```batch
netstat -ano | findstr :8000
taskkill /PID <PID> /F
```

**Linux/macOS:**
```bash
lsof -i :8000
kill -9 <PID>
```

**Or use different port:**
```bash
uvicorn main:app --reload --port 8001
```

### ❌ Node Modules Conflicts

**Error:**
```
npm ERR! peer dep missing
npm ERR! Invalid version
```

**Solution:**

```bash
# Delete node_modules and package-lock.json
cd Frontend
rm -rf node_modules package-lock.json    # Linux/macOS
rmdir /s node_modules                    # Windows

# Reinstall fresh
npm install
```

### ❌ Database Connection Failed

**Error:**
```
psycopg2.OperationalError: could not connect to server
pymongo.errors.ServerSelectionTimeoutError
```

**Solution:**

**Verify services running:**

```bash
# PostgreSQL
psql -U username -d movie_db

# MongoDB
mongosh

# Neo4j
curl http://localhost:7474
```

**Update .env credentials:**
```env
URL_DATABASE=postgresql://CORRECT_USER:CORRECT_PASSWORD@localhost:5432/CORRECT_DB
MONGO_URI=mongodb://localhost:27017/
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=CORRECT_PASSWORD
```

**Restart backend:**
```bash
# Kill current process, then:
uvicorn main:app --reload
```

### ❌ pip vs pip3 Confusion

**Error:**
```
pip: command not found
```

**Solution:**

```bash
# Use the same Python that created venv
# If venv created with python3, use:
python3 -m pip install -r requirements.txt

# Or activate venv first:
source venv/bin/activate  # Linux/macOS
venv\Scripts\activate     # Windows
pip install -r requirements.txt
```

---

## 📞 Getting Help

### Check Logs

**Backend logs:**
```bash
# Terminal where backend is running shows all logs
# Look for ERROR or WARNING messages
```

**Frontend logs:**
```bash
# Browser console (F12 → Console tab)
# Shows React errors and warnings
```

### Verify Structure

```bash
# Check Backend structure
Backend/
├── main.py              ✅ Must exist
├── database/
├── models/
├── routers/
└── requirements.txt

# Check Frontend structure
Frontend/
├── package.json         ✅ Must exist
├── src/
└── vite.config.js
```

### Documentation

Refer to specific setup guides:
- [Backend/README.md](Backend/README.md) - Backend detailed setup
- [Frontend/README.md](Frontend/README.md) - Frontend detailed setup
- [README.md](README.md) - Project overview

---

## ✅ Success Indicators

Your setup is complete when:

1. ✅ Backend running without errors at http://localhost:8000/docs
2. ✅ Frontend running without errors at http://localhost:5173
3. ✅ .env exists in both project root AND Backend/
4. ✅ All three databases connected (check backend logs)
5. ✅ Can see API documentation at /docs endpoint

**You're ready to develop!** 🎉
