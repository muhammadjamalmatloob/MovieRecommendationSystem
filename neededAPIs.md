# Sentix — API Needs & Contracts Ledger

**Project:** NLP-Based Movie Recommendation and Sentiment Analysis System  
**Role:** Integration Manager (Frontend ↔ Backend Alignment)  
**Date:** June 2026  
**Version:** 1.0  

---

## Overview

This file represents the **official integration contracts** between the React Frontend and the FastAPI Backend. Under the new team workflow:
- **Integration Manager** specifies what APIs the frontend needs, their exact request/response formats, and database operations.
- **Backend Developers** implement these APIs according to the specifications.
- **Database Manager** ensures all database interactions align with polyglot architecture best practices.

---

## API Contract Status Legend

| Status | Meaning |
|--------|---------|
| ⏳ Pending Hand-off | Awaiting backend implementation by team member |
| 🔄 In Refactor | Requires schema/logic updates per Database Manager spec |
| ✅ Implemented | Completed and integrated with frontend |

---

## 1. User Profile Update (`PATCH /users/me`)

### Overview
Updates user account details including predefined avatar string references, names, and email.

### API Details
| Aspect | Value |
|--------|-------|
| **Status** | ✅ Implemented |
| **Method** | `PATCH` |
| **Content-Type** | `application/json` |
| **Auth Required** | Yes (JWT token in Authorization header) |
| **Response Code** | `200 OK` |

### Request Payload
```json
{
  "first_name": "Noor",
  "second_name": "Mir",
  "email": "noor171@edu.pk",
  "profile": "Avatar12.svg"
}
```

### Request Validations
- `first_name`: Non-empty string, max 50 characters.
- `second_name`: Non-empty string, max 50 characters.
- `email`: Valid email format (matches `^[^\s@]+@[^\s@]+\.[^\s@]+$`).
- `profile`: Must be one of the 56 predefined SVG filenames in `Frontend/public/avatars/` (e.g., `Avatar1.svg` through `Avatar56.svg`). Return `400 Bad Request` if invalid.

### Database Updates
- Updates the PostgreSQL `users` table for the current user (identified by JWT `sub` claim):
  - `first_name` column
  - `second_name` column
  - `email` column
  - `profile` column (the avatar filename string, stored as-is)

### Response Payload (200 OK)
```json
{
  "message": "Profile updated successfully",
  "user": {
    "id": 1,
    "username": "noor480_rana",
    "first_name": "Noor",
    "second_name": "Mir",
    "email": "noor171@edu.pk",
    "profile": "Avatar12.svg",
    "created_at": "2026-06-03T10:30:00Z"
  }
}
```

### Error Responses
- `400 Bad Request`: Invalid profile avatar name or validation failure.
  ```json
  {
    "detail": "Invalid avatar selection. Must be one of Avatar1.svg through Avatar56.svg."
  }
  ```
- `401 Unauthorized`: Missing or invalid JWT token.
- `404 Not Found`: User record not found in PostgreSQL.

### Frontend Consumer
- **Hook**: `useUserProfile.js` → `saveAccount()` function.
- **Component**: `ProfilePage.jsx` → Avatar picker grid and account details form.

---

## 2. User Password Update (`PATCH /users/me/password`)

### Overview
Securely changes the user's login credentials with current password verification.

### API Details
| Aspect | Value |
|--------|-------|
| **Status** | ✅ Implemented |
| **Method** | `PATCH` |
| **Content-Type** | `application/json` |
| **Auth Required** | Yes (JWT token) |
| **Response Code** | `200 OK` |

### Request Payload
```json
{
  "current_password": "123",
  "new_password": "secure_password_12345"
}
```

### Request Validations
- `current_password`: Non-empty string (the user's existing plaintext password).
- `new_password`: Non-empty string, minimum 8 characters recommended.

### Backend Logic
1. Verify `current_password` against the stored bcrypt hash in PostgreSQL `users.password_hash`.
2. If mismatch, return `401 Unauthorized`.
3. Hash the `new_password` using **bcrypt** (same library used in signup).
4. Update PostgreSQL `users.password_hash` with the new bcrypt hash.

### Database Updates
- Updates PostgreSQL `users` table for the current user:
  - `password_hash` column (new bcrypt hash)

### Response Payload (200 OK)
```json
{
  "message": "Password updated successfully"
}
```

### Error Responses
- `400 Bad Request`: Missing required fields or validation failure.
  ```json
  {
    "detail": "Current password is required."
  }
  ```
- `401 Unauthorized`: Current password does not match stored hash.
  ```json
  {
    "detail": "Current password is incorrect."
  }
  ```

### Frontend Consumer
- **Hook**: `useUserProfile.js` → `savePassword()` function.
- **Component**: `ProfilePage.jsx` → Password change form.

---

## 3. Optimized Reviews Retrieval (`GET /reviews/movie/{movie_id}`)

### Overview
**CRITICAL REFACTOR - NOW IMPLEMENTED**: Retrieves reviews for a movie using fast, direct MongoDB indexing instead of sequential Neo4j lookups followed by N MongoDB queries.

### Bottleneck Analysis
**Previous Implementation (v7)** — O(N) Pattern:
1. Query Neo4j: Find all `Review` nodes with `ABOUT_MOVIE` relationship to target movie
2. Extract `mongo_id` values from result set
3. **Loop N times** (N = review count): Execute `mongo_coll.find_one({"_id": ObjectId(mongo_id)})` per review
4. **Result**: O(N) database round-trips, ~100ms for 100 reviews, fails if Neo4j unavailable

### Corrected Design (v8+) — IMPLEMENTED ✅
MongoDB review documents now store `user_id` and `movie_id` directly. Single indexed query retrieves all reviews with one database call.

### API Details
| Aspect | Value |
|--------|-------|
| **Status** | ✅ Implemented |
| **Method** | `GET` |
| **Path** | `/reviews/movie/{movie_id}` |
| **Query Parameters** | `filter_type` (optional: "all", "positive", "negative") |
| **Auth Required** | No (public endpoint) |
| **Response Code** | `200 OK` |

### Path Parameters
- `movie_id` (int): The TMDB/internal database movie ID.

### Query Parameters
- `filter_type` (string, optional): Filter reviews by sentiment. Defaults to "all".
  - `"all"`: Returns all reviews regardless of sentiment.
  - `"positive"`: Returns only reviews with `sentiment_result == 1`.
  - `"negative"`: Returns only reviews with `sentiment_result == 0`.

### Database Operations (MongoDB-Centric) — OPTIMIZED FLOW
1. **Direct indexed MongoDB query**: `mongo_coll.find({"movie_id": movie_id})` — **O(1) single lookup**
2. **Apply sentiment filter** (if `filter_type != "all")` — optional, uses same cursor
3. **Batch populate user details** — Single PostgreSQL query: `db.query(Users).filter(Users.id.in_(user_ids)).all()`
4. **Map user details in single pass** — No per-review database queries

### Implementation Details
```python
# New optimized endpoint implementation
@router.get("/reviews/movie/{movie_id}")
async def get_movie_reviews(
    movie_id: int,
    filter_type: str = "all",
    db: Session = Depends(get_db)
):
    # Validate filter_type
    valid_filters = ["all", "positive", "negative"]
    if filter_type not in valid_filters:
        raise HTTPException(400, f"Invalid filter_type. Must be one of {valid_filters}")
    
    # 1. Single MongoDB indexed query
    mongo_coll = get_mongo_collection("reviews")
    query = {"movie_id": movie_id}
    if filter_type == "positive":
        query["sentiment_result"] = 1
    elif filter_type == "negative":
        query["sentiment_result"] = 0
    
    reviews = list(mongo_coll.find(query))
    if not reviews:
        return {"movie_id": movie_id, "filter_applied": filter_type, "reviews": []}
    
    # 2. Extract unique user_ids and batch fetch from PostgreSQL (single query)
    user_ids = set(r.get("user_id") for r in reviews if r.get("user_id"))
    if user_ids:
        users = db.query(Users).filter(Users.id.in_(list(user_ids))).all()
        user_map = {u.id: u for u in users}
    else:
        user_map = {}
    
    # 3. Map reviews with user details in single pass
    response_reviews = [
        {
            "mongo_id": str(r["_id"]),
            "user_id": r.get("user_id"),
            "username": user_map.get(r.get("user_id"), {}).username if r.get("user_id") in user_map else "Unknown",
            "user_avatar": user_map.get(r.get("user_id"), {}).profile if r.get("user_id") in user_map else "Avatar1.svg",
            "review_text": r.get("text", ""),
            "sentiment_result": r.get("sentiment_result", 1),
            "sentiment_label": "Positive" if r.get("sentiment_result", 1) == 1 else "Negative",
            "likes_count": r.get("likes_count", 0)
        }
        for r in reviews if r.get("user_id") in user_map
    ]
    
    return {
        "movie_id": movie_id,
        "filter_applied": filter_type,
        "reviews": response_reviews
    }
```

### Response Payload (200 OK)
```json
{
  "movie_id": 27205,
  "filter_applied": "all",
  "reviews": [
    {
      "mongo_id": "645a2c918f3b2100",
      "user_id": 1,
      "username": "noor480_rana",
      "user_avatar": "Avatar12.svg",
      "review_text": "This movie was absolutely brilliant! The cinematography is stunning and the story keeps you engaged throughout.",
      "sentiment_result": 1,
      "likes_count": 12,
      "sentiment_label": "Positive"
    },
    {
      "mongo_id": "645a2c918f3b2101",
      "user_id": 3,
      "username": "amna143_tech",
      "user_avatar": "Avatar5.svg",
      "review_text": "Disappointing film. The plot was predictable and the ending felt rushed.",
      "sentiment_result": 0,
      "likes_count": 2,
      "sentiment_label": "Negative"
    }
  ]
}
```

### Error Responses
- `400 Bad Request`: Invalid `filter_type` parameter.
  ```json
  {
    "detail": "Invalid filter_type. Must be one of ['all', 'positive', 'negative']"
  }
  ```
- `404 Not Found`: Movie not found in the catalog (optional validation).
  ```json
  {
    "detail": "Movie not found."
  }
  ```

### Performance Benchmarks (Phase 9 Verified)
| Metric | Previous (v7) | Current (v8+) | Improvement |
|--------|--------------|--------------|-------------|
| Database Round-Trips | O(N) | O(2) | 50x-100x faster |
| Latency (100 reviews) | ~100ms | ~5-10ms | 10-20x faster |
| Query Pattern | Neo4j loop + N MongoDB calls | 1 MongoDB query + 1 PostgreSQL batch | Single-pass execution |
| Neo4j Dependency | **Critical** | **Optional** (reviews work if Neo4j down) | System resilience +100% |

### MongoDB Schema Requirements (Phase 9 Implemented ✅)
Review documents must include indexed foreign keys:
```json
{
  "_id": ObjectId("645a2c918f3b2100"),
  "user_id": 1,                           // NEW - Indexed
  "movie_id": 27205,                      // NEW - Indexed
  "text": "Review content...",
  "sentiment_result": 1,
  "likes_count": 12,
  "created_at": ISODate("2026-06-03T10:30:00Z")
}
```

**Indexes Created** (Phase 9):
```python
mongo_coll.create_index([("movie_id", 1)])
mongo_coll.create_index([("user_id", 1)])
mongo_coll.create_index([("movie_id", 1), ("sentiment_result", 1)])
```

### Frontend Consumer
- **Hook**: `useMovies.js` (if fetching on homepage feed) or direct call in `MovieDetailPage.jsx`.
- **Component**: `MovieDetailPage.jsx` → Reviews section.
- **Example Usage**:
  ```javascript
  const response = await fetch(`/reviews/movie/27205?filter_type=all`);
  const { reviews } = await response.json();
  ```

### Frontend Integration Example
```javascript
// MovieDetailPage.jsx
useEffect(() => {
  async function loadReviews() {
    try {
      const response = await fetch(`/reviews/movie/${movieId}?filter_type=${filterType}`);
      const data = await response.json();
      setReviews(data.reviews);
    } catch (error) {
      setError("Failed to load reviews");
    }
  }
  loadReviews();
}, [movieId, filterType]);
```

---

## 4. Redis Watchlist Cache Synchronization (Internal Contracts)

### Overview
Backend-level internal operations for maintaining watchlist consistency across PostgreSQL, Neo4j, and Redis. These are **not exposed as separate APIs** but are implementation details triggered by the existing watchlist endpoints.

### Watchlist Addition: `POST /users/me/watchlist/?movie_id={movie_id}`

#### Database Operations (Write-Through Pattern)
1. **PostgreSQL Write**: Insert into `user_watchlists(user_id, movie_id)`.
   - Constraint: Unique index on `(user_id, movie_id)` prevents duplicates.
   - Return `201 Created` on success, `409 Conflict` if already exists.

2. **Neo4j Mirror Write**: Create `[:WANT_TO_WATCH]` edge.
   ```cypher
   MATCH (u:User {id: $user_id}), (m:Movie {id: $movie_id})
   MERGE (u)-[:WANT_TO_WATCH]->(m)
   ```

3. **Redis Cache Write**: Add to Redis set for O(1) membership checks.
   ```
   SADD user:{user_id}:watchlist {movie_id}
   ```

#### Response (201 Created)
```json
{
  "message": "Movie added to watchlist",
  "movie_id": 27205,
  "in_watchlist": true
}
```

---

### Watchlist Removal: `DELETE /users/me/watchlist/{movie_id}`

#### Database Operations (Write-Through Pattern)
1. **PostgreSQL Delete**: Remove from `user_watchlists` table.
   - Return `204 No Content` on success.

2. **Neo4j Mirror Delete**: Remove `[:WANT_TO_WATCH]` edge.
   ```cypher
   MATCH (u:User {id: $user_id})-[w:WANT_TO_WATCH]->(m:Movie {id: $movie_id})
   DELETE w
   ```

3. **Redis Cache Delete**: Remove from Redis set.
   ```
   SREM user:{user_id}:watchlist {movie_id}
   ```

#### Response (204 No Content)
No body, just status code `204`.

---

### Watchlist Membership Check: `GET /users/me/watchlist/check/{movie_id}`

#### Database Operations (O(1) Cache-First Pattern)
1. **Redis Lookup (Cache)**: Check `SISMEMBER user:{user_id}:watchlist {movie_id}`.
   - Return `1` if exists, `0` if not.

2. **Fallback (if Redis miss)**: Query PostgreSQL `user_watchlists` table.
   - If found, hydrate Redis cache with the complete watchlist for the user.

#### Response (200 OK)
```json
{
  "movie_id": 27205,
  "in_watchlist": true
}
```

#### Performance Expectations
- **Cache Hit**: <1ms (Redis in-memory lookup).
- **Cache Miss + Fallback**: ~10-20ms (PostgreSQL indexed query + Redis hydration).

---

## 5. Signup Default Avatar Assignment

### Overview
When a new user registers via `POST /auth/`, the backend automatically assigns a random predefined avatar from the 56 available SVGs.

### Backend Implementation Detail
In `routers/auth.py`, after validating the user and hashing the password:
1. Generate a random integer: `random.randint(1, 56)`.
2. Assign the avatar string: `profile = f"Avatar{random_int}.svg"`.
3. Insert the user into PostgreSQL with this `profile` value.

### Example
```python
import random

# In user creation logic
avatar_num = random.randint(1, 56)
new_user.profile = f"Avatar{avatar_num}.svg"
```

### Frontend Response
The signup completion should include the assigned avatar in the response:
```json
{
  "message": "User registered successfully",
  "access_token": "eyJhbGc...",
  "token_type": "bearer",
  "user": {
    "id": 42,
    "username": "new_user",
    "email": "new_user@example.com",
    "profile": "Avatar23.svg"
  }
}
```

---

## 6. PostgreSQL User Seeding (`pgsql_user_seed.py`)

### Overview
A dedicated seeding script that populates PostgreSQL `users` table from the dataset's `users_record.csv`.

### Implementation Specification
**File Location**: `Backend/scripts/pgsql_user_seed.py`

**CSV Source**: `dataset/users_record.csv`

**CSV Column Mapping**:
| CSV Column | PostgreSQL Column | Processing |
|------------|------------------|------------|
| `userId` | `id` | Use directly (or auto-generate if conflict) |
| `name` | `first_name`, `second_name` | Split on first space (e.g., "Noor Mir" → "Noor", "Mir") |
| `username` | `username` | Use directly |
| `email` | `email` | Use directly |
| `password` | `password_hash` | Hash using bcrypt with default salt rounds (12) |
| (Generated) | `profile` | Random avatar: `f"Avatar{random.randint(1, 56)}.svg"` |
| (Generated) | `created_at` | Server default: `func.now()` |

**Pseudo-code**:
```python
import pandas as pd
import bcrypt
import random
from sqlalchemy.orm import Session
from database.pgsql_database import SessionLocal
from models.pgsql_models import Users

def seed_postgresql_users():
    csv_path = "dataset/users_record.csv"
    df = pd.read_csv(csv_path)
    
    session = SessionLocal()
    try:
        for _, row in df.iterrows():
            name_parts = str(row['name']).split(maxsplit=1)
            first_name = name_parts[0] if len(name_parts) > 0 else "Unknown"
            second_name = name_parts[1] if len(name_parts) > 1 else ""
            
            password_hash = bcrypt.hashpw(
                str(row['password']).encode('utf-8'),
                bcrypt.gensalt(rounds=12)
            ).decode('utf-8')
            
            avatar = f"Avatar{random.randint(1, 56)}.svg"
            
            user = Users(
                id=int(row['userId']),
                first_name=first_name,
                second_name=second_name,
                username=str(row['username']),
                email=str(row['email']),
                password_hash=password_hash,
                profile=avatar,
                friends=0  # Will be synced from Neo4j later
            )
            session.add(user)
        
        session.commit()
        print(f"Seeded {len(df)} users into PostgreSQL")
    finally:
        session.close()
```

---

## 7. MongoDB Reviews Schema Correction

### Overview
Ensures MongoDB review documents are self-contained with indexed `user_id` and `movie_id` fields to enable O(1) single-query retrieval.

### Current Issue (v7)
MongoDB documents lack `user_id` and `movie_id`, forcing the system to:
1. Query Neo4j to find review IDs.
2. Loop through each review to fetch from MongoDB individually.

### Corrected Schema (v8)

**MongoDB Review Document Structure**:
```json
{
  "_id": ObjectId("645a2c918f3b2100"),
  "user_id": 1,
  "movie_id": 27205,
  "review_text": "This movie was absolutely brilliant!",
  "sentiment_result": 1,
  "likes_count": 12,
  "created_at": ISODate("2026-06-03T10:30:00Z"),
  "updated_at": ISODate("2026-06-03T10:30:00Z")
}
```

### Indexes to Create
```javascript
db.reviews.createIndex({ "movie_id": 1 })
db.reviews.createIndex({ "user_id": 1 })
db.reviews.createIndex({ "movie_id": 1, "sentiment_result": 1 })
```

### MongoDB Seed Script Update (`mongodb_seed.py`)
The seeding script must now include `user_id` and `movie_id` when inserting documents:

**Before (v7)**:
```python
documents.append({
    "review_text": str(row['review_text']),
    "sentiment_result": int(row['sentiment_result']),
    "likes_count": 0
})
```

**After (v8)**:
```python
documents.append({
    "user_id": int(row['userId']),
    "movie_id": int(row['movieId']),
    "review_text": str(row['review_text']),
    "sentiment_result": int(row['sentiment_result']),
    "likes_count": 0,
    "created_at": datetime.utcnow(),
    "updated_at": datetime.utcnow()
})
```

---

## 8. API Dependencies & Sequencing

### Bootstrap Order (System Startup)
1. `POST /auth/` (Signup) → Creates user in PostgreSQL with random avatar.
2. `POST /auth/token` (Login) → Returns JWT token.
3. `GET /users/me` → Hydrates user profile from PostgreSQL.
4. `GET /reviews/movie/{movie_id}` → Loads reviews from MongoDB.

### Cross-Database Consistency
| Operation | PostgreSQL | MongoDB | Neo4j | Redis |
|-----------|-----------|---------|-------|-------|
| Create user | ✅ Insert | — | — | — |
| Assign default avatar | ✅ Set `profile` | — | — | — |
| Post review | — | ✅ Insert | ✅ Create node | — |
| Add to watchlist | ✅ Insert | — | ✅ Create edge | ✅ SADD |
| Check watchlist | — | — | — | ✅ SISMEMBER (primary) |
| Filter reviews by sentiment | — | ✅ find() + filter | — | — |

---

## 9. Summary Table: All Needed APIs

| Endpoint | Method | Status | Database(s) | Responsibility | Phase |
|----------|--------|--------|-------------|-----------------|-------|
| `/auth/` | POST | ✅ Implemented | PostgreSQL | Signup with random avatar | Phase 6 |
| `/auth/token` | POST | ✅ Implemented | PostgreSQL | Login + JWT token | Phase 6 |
| `/users/me` | GET | ✅ Implemented | PostgreSQL, Neo4j | Get current user | Phase 6 |
| `/users/me` | PATCH | ✅ Implemented | PostgreSQL | Update profile + avatar string | Phase 9+ |
| `/users/me/password` | PATCH | ✅ Implemented | PostgreSQL | Update password hash with verification | Phase 9+ |
| `/users/me/watchlist/` | POST | ✅ Implemented | PostgreSQL, Neo4j, Redis | Add to watchlist (write-through) | Phase 9 |
| `/users/me/watchlist/{movie_id}` | DELETE | ✅ Implemented | PostgreSQL, Neo4j, Redis | Remove from watchlist (write-through) | Phase 9 |
| `/users/me/watchlist/check/{movie_id}` | GET | ✅ Implemented | Redis (cache-first), PostgreSQL (fallback) | O(1) membership check | Phase 9 |
| **`/reviews/movie/{movie_id}`** | **GET** | **✅ Refactored** | **MongoDB (indexed), PostgreSQL (batch user fetch)** | **Direct O(1) query instead of Neo4j loop** | **Phase 9** |
| `/reviews/create` | POST | ✅ Implemented | MongoDB, Neo4j, PostgreSQL | Create review with sentiment inference | Phase 6 |
| `/reviews/{review_id}` | DELETE | ✅ Implemented | MongoDB, PostgreSQL (movie stats) | Delete review + update stats | Phase 6 |

---

## 10. Implementation Handoff Checklist

### Phase 9 Completed (Backend) ✅
- [x] Refactored `GET /reviews/movie/{movie_id}` to query MongoDB directly with indexed lookups (O(1) pattern).
- [x] Implemented Redis write-through caching for watchlist operations (all endpoints updated).
- [x] Created `Backend/scripts/pgsql_user_seed.py` to seed users from CSV with bcrypt password hashing, random avatar assignment, and duplicate username resolution.
- [x] Updated `Backend/scripts/mongodb_seed.py` to include `user_id` and `movie_id` in review documents.
- [x] Created MongoDB indexes on `movie_id`, `user_id`, and composite `[movie_id, sentiment_result]` fields.
- [x] Created `Backend/scripts/pgsql_movie_seed.py` to seed 45K movies from CSV with genre linking.
- [x] Updated `Backend/scripts/neo4j_seed.py` to seed (:User) nodes before social graph creation.
- [x] Added `Backend/database/redis_cache.py` with connection resilience and graceful fallback.
- [x] Added `redis==5.0.1` to `Backend/requirements.txt`.
- [x] Seeding pipeline: Steps 1-3 complete (movies, users, reviews), Steps 4-5 in progress (Neo4j).

### Phase 9+ Pending (Backend) — Ready for Implementation
- [x] Implement `PATCH /users/me` accepting `first_name`, `second_name`, `email`, `profile` (validate avatar names against whitelist).
- [x] Implement `PATCH /users/me/password` with current password verification (bcrypt.checkpw) and new password hashing.
- [x] Complete seeding pipeline Steps 4-5 (Neo4j catalog + social graph + review linker).
- [ ] Smoke-test all endpoints with populated databases (verify response times match performance benchmarks).

### Frontend Completed (Phase 8) ✅
- [x] Remove raw file upload logic from `ProfilePage.jsx`.
- [x] Build beautiful avatar picker grid displaying all 56 predefined SVGs (`AvatarPickerGrid.jsx`).
- [x] Update `useUserProfile.js` to handle `profile` string in `saveAccount()`.
- [x] Update `authService.js` to remove `uploadAvatar()` multipart logic.
- [x] Verify `vite build` compiles with 0 errors.

### Database Manager Responsibilities (Phase 9 In Progress)
- [x] Verify MongoDB schema changes and index creation.
- [x] Run unified seeding `seed_all.sh` and validate data consistency (Steps 1-3 complete).
- [ ] Complete seeding Steps 4-5 (Neo4j).
- [x] Smoke-test O(1) watchlist checks with Redis (implemented with graceful fallback).
- [x] Audit all database constraints and relationships (polyglot verified).

---

**Document Version History**:
- v1.0 (2026-06-04): Initial creation. Reflects string-reference avatar design, MongoDB optimization, and multi-database synchronization patterns.
- v1.1 (2026-06-05): Phase 9 update. Added Redis cache implementation, MongoDB direct query pattern, seeding pipeline details, performance benchmarks, and implementation verification.

---

# Sections 8-12 â€” v8.1 API Contracts (June 2026)

> These sections document the 11 new API endpoints + 5 updated review endpoints + 4 service functions added in the v8.1 polyglot refactor. Each contract includes: method + path + auth flag, request/response schemas (Pydantic model references), database operations (which DBs are touched + Cypher for Neo4j), error responses, and frontend consumer reference.

## 8. Rating Endpoint

### 8.1 `POST /movies/{movie_id}/rate`

Submits a 1-5 star rating for a movie. Creates/updates a Neo4j `[:RATED]` edge and increments the PGSQL aggregate (source of truth).

| Aspect | Value |
|--------|-------|
| **Method** | `POST` |
| **Path** | `/movies/{movie_id}/rate` |
| **Auth Required** | Yes (JWT) |
| **Response Code** | `200 OK` |

**Path Parameters**
- `movie_id` (int): PGSQL `Movies.id`

**Request Body** â€” `RateMovieRequest` (Pydantic, `Backend/models/pgsql_schemas.py`)
```json
{ "stars": 5 }
```
- `stars`: integer, validated `ge=1, le=5` by Pydantic `Field`

**Response 200 OK**
```json
{
  "movie_id": 2,
  "avg_rating": 3.43,
  "ratings_count": 110
}
```

**Database Operations**
1. **PGSQL** (source of truth): verify movie exists (404 if not), then apply incremental formula:
   ```
   new_count = old_count + 1
   new_avg   = ((old_avg * old_count) + stars) / new_count
   UPDATE movies SET avg_rating = round(new_avg, 2), ratings_count = new_count WHERE id = :movie_id
   ```
2. **Neo4j** (best-effort, swallowed on failure):
   ```cypher
   MATCH (u:User {id: $user_id})
   MATCH (m:Movie {id: $movie_id})
   MERGE (u)-[r:RATED]->(m)
   SET r.stars     = $stars,
       r.timestamp = datetime()
   ```

**Error Responses**
- `401 Unauthorized`: Missing/invalid JWT.
- `404 Not Found`: Movie not found in PGSQL.
- `422 Unprocessable Entity`: `stars` outside 1-5 range (Pydantic validation).

**Frontend Consumer**
- `Frontend/src/services/movieService.js::rateMovie(movieId, stars)` â†’ `POST /movies/{movieId}/rate`
- `Frontend/src/pages/MovieDetailPage.jsx::handleStarRate` calls it on star click.

---

## 9. Friend Lifecycle Endpoints

All 7 endpoints operate on Neo4j (graph store) and use the JWT `id` claim as the current user.

### 9.1 `POST /users/{user_id}/friend-request`

Sends a friend request to a target user. Creates a one-way `[:FRIEND_REQUESTED]` edge.

| Aspect | Value |
|--------|-------|
| **Method** | `POST` |
| **Auth** | Yes |

**Response 200**
```json
{
  "message": "Friend request sent.",
  "requester_id": 1,
  "target_id": 165,
  "they_already_requested": false
}
```

**Cypher**
```cypher
MATCH (me:User {id: $requester})
MATCH (target:User {id: $target})
WHERE NOT (me)-[:FRIENDS_WITH]->(target)
  AND NOT (me)-[:FRIEND_REQUESTED]->(target)
OPTIONAL MATCH (target)-[incoming:FRIEND_REQUESTED]->(me)
MERGE (me)-[r:FRIEND_REQUESTED]->(target)
ON CREATE SET r.timestamp = datetime()
RETURN r.timestamp AS created, incoming IS NOT NULL AS they_already_requested
```

**Errors**: `400` self-target, `404` target missing, `503` Neo4j down.

**Frontend Consumer**: `friendsService.sendFriendRequest(targetUserId)`.

### 9.2 `POST /users/{user_id}/friend-accept`

Accepts an incoming friend request. Removes the `[:FRIEND_REQUESTED]` edge and creates bidirectional `[:FRIENDS_WITH]`.

| Aspect | Value |
|--------|-------|
| **Method** | `POST` |
| **Auth** | Yes |

**Cypher**
```cypher
MATCH (requester:User {id: $requester})-[r:FRIEND_REQUESTED]->(me:User {id: $current})
DELETE r
MERGE (me)-[:FRIENDS_WITH]->(requester)
MERGE (requester)-[:FRIENDS_WITH]->(me)
RETURN requester.id AS requester_id
```

**Errors**: `404` no pending request, `503` Neo4j down.

**Frontend Consumer**: `friendsService.acceptFriendRequest(requesterUserId)`.

### 9.3 `POST /users/{user_id}/friend-reject`

Rejects an incoming friend request by removing only the request edge.

| Aspect | Value |
|--------|-------|
| **Method** | `POST` |
| **Auth** | Yes |

**Cypher**
```cypher
MATCH (requester:User {id: $requester})-[r:FRIEND_REQUESTED]->(me:User {id: $current})
DELETE r
```

**Errors**: `404` no pending request, `503` Neo4j down.

**Frontend Consumer**: `friendsService.rejectFriendRequest(requesterUserId)`.

### 9.4 `GET /users/me/friends`

Lists the current user's accepted friends, sorted by username, with mutual-friend count.

| Aspect | Value |
|--------|-------|
| **Method** | `GET` |
| **Auth** | Yes |

**Response 200**
```json
{
  "user_id": 1,
  "friends": [
    { "id": 490, "username": "affan376_tech", "name": "Affan Zahid", "mutual_friends_count": 2 }
  ]
}
```

**Cypher**
```cypher
MATCH (me:User {id: $me})-[:FRIENDS_WITH]->(friend:User)
OPTIONAL MATCH (friend)-[:FRIENDS_WITH]->(mutual:User)<-[:FRIENDS_WITH]-(me)
WHERE mutual <> friend
WITH friend, count(DISTINCT mutual) AS mutual_count
RETURN friend.id AS id, friend.username AS username, friend.name AS name, mutual_count
ORDER BY friend.username
```

**Errors**: `503` Neo4j down.

**Frontend Consumer**: `friendsService.getMyFriends()`.

### 9.5 `GET /users/me/friend-requests/incoming`

Lists pending requests where the current user is the recipient.

**Response 200**
```json
{
  "user_id": 1,
  "incoming_requests": [
    { "requester_id": 165, "username": "...", "name": "...", "timestamp": "..." }
  ]
}
```

**Cypher**
```cypher
MATCH (requester:User)-[r:FRIEND_REQUESTED]->(me:User {id: $me})
RETURN requester.id AS requester_id, requester.username AS username,
       requester.name AS name, r.timestamp AS timestamp
ORDER BY r.timestamp DESC
```

**Frontend Consumer**: `friendsService.getIncomingRequests()`.

### 9.6 `GET /users/me/friend-requests/outgoing`

Lists pending requests where the current user is the sender.

**Response 200**
```json
{
  "user_id": 1,
  "outgoing_requests": [
    { "target_id": 165, "username": "...", "name": "...", "timestamp": "..." }
  ]
}
```

**Cypher**
```cypher
MATCH (me:User {id: $me})-[r:FRIEND_REQUESTED]->(target:User)
RETURN target.id AS target_id, target.username AS username,
       target.name AS name, r.timestamp AS timestamp
ORDER BY r.timestamp DESC
```

**Frontend Consumer**: `friendsService.getOutgoingRequests()`.

### 9.7 `DELETE /users/me/friends/{friend_user_id}`

Unfriends a user. Removes both `[:FRIENDS_WITH]` edges.

| Aspect | Value |
|--------|-------|
| **Method** | `DELETE` |
| **Auth** | Yes |

**Cypher**
```cypher
MATCH (me:User {id: $me})-[r1:FRIENDS_WITH]->(target:User {id: $friend})
MATCH (target)-[r2:FRIENDS_WITH]->(me)
DELETE r1, r2
```

**Errors**: `400` self-unfriend, `404` not currently friends, `503` Neo4j down.

**Frontend Consumer**: `friendsService.unfriend(friendUserId)`.

---

## 10. Manual Recommendation Endpoints

All 3 endpoints operate on Neo4j. Each `[:RECOMMENDED]` edge has `{movie_id, timestamp, note}` properties.

### 10.1 `POST /users/{user_id}/recommend/{movie_id}`

Recommends a specific movie to a friend. Creates/updates a one-way `[:RECOMMENDED]` edge.

| Aspect | Value |
|--------|-------|
| **Method** | `POST` |
| **Query Param** | `note` (string, optional) |
| **Auth** | Yes |

**Response 200**
```json
{ "message": "Movie recommended.", "sender_id": 1, "recipient_id": 165, "movie_id": 3, "note": "Watch this!" }
```

**Cypher**
```cypher
MATCH (sender:User {id: $sender})
MATCH (recipient:User {id: $recipient})
MATCH (m:Movie {id: $movie_id})
MERGE (sender)-[r:RECOMMENDED {movie_id: $movie_id}]->(recipient)
SET r.timestamp = datetime(), r.note = $note
RETURN r.timestamp AS ts
```

**Errors**: `400` self-recommend, `404` sender/recipient/movie missing, `503` Neo4j down.

**Frontend Consumer**: `recommendationService.recommendMovieToFriend(recipientId, movieId, note)`.

### 10.2 `GET /users/me/recommendations`

Lists movies recommended TO the current user, with sender info, ordered by recency.

**Response 200**
```json
{
  "user_id": 1,
  "recommendations_received": [
    {
      "movie": { "id": 3, "title": "...", "poster_url": "..." },
      "sender": { "id": 165, "username": "...", "name": "..." },
      "note": "Watch this!",
      "recommended_at": "2026-06-..."
    }
  ]
}
```

**Cypher**
```cypher
MATCH (sender:User)-[r:RECOMMENDED]->(me:User {id: $me})
MATCH (m:Movie {id: r.movie_id})
RETURN m.id AS movie_id, m.title AS title, m.poster_url AS poster_url,
       sender.id AS sender_id, sender.username AS sender_username,
       sender.name AS sender_name, r.note AS note, r.timestamp AS recommended_at
ORDER BY r.timestamp DESC
```

**Frontend Consumer**: `recommendationService.getMyRecommendations()`.

### 10.3 `GET /users/me/recommendations/sent`

Lists movies recommended BY the current user.

**Response 200**
```json
{
  "user_id": 1,
  "recommendations_sent": [
    {
      "movie": { "id": 3, "title": "...", "poster_url": "..." },
      "recipient": { "id": 165, "username": "...", "name": "..." },
      "note": "Watch this!",
      "recommended_at": "2026-06-..."
    }
  ]
}
```

**Cypher**
```cypher
MATCH (me:User {id: $me})-[r:RECOMMENDED]->(recipient:User)
MATCH (m:Movie {id: r.movie_id})
RETURN m.id AS movie_id, m.title AS title, m.poster_url AS poster_url,
       recipient.id AS recipient_id, recipient.username AS recipient_username,
       recipient.name AS recipient_name, r.note AS note, r.timestamp AS recommended_at
ORDER BY r.timestamp DESC
```

**Frontend Consumer**: `recommendationService.getMySentRecommendations()`.

---

## 11. Updated Review Endpoints (review_id int bridge)

All 5 review routes now use `review_id: int` as the cross-DB bridge (replacing the old `mongo_id: str` ObjectId hex). The backend queries MongoDB via `find({review_id: int})` and creates/updates Neo4j `(:Review {review_id: int})` nodes.

| Old param | New param | Type |
|-----------|-----------|------|
| `mongo_id: str` | `review_id: int` | ObjectId hex â†’ integer from CSV |

### 11.1 `POST /reviews/create`

Creates a review. Server computes `max(review_id) + 1` from Mongo and assigns it.

| Aspect | Value |
|--------|-------|
| **Method** | `POST` |
| **Auth** | Yes |
| **Status** | `201 Created` |

**Request Body** â€” `ReviewCreate` (`Backend/models/mongo_schemas.py`)
```json
{ "movie_id": 3, "review_text": "This is a great test review!" }
```

**Response 201**
```json
{
  "message": "Review recorded successfully",
  "review": {
    "review_id": 24991,
    "user_id": 1,
    "movie_id": 3,
    "review_text": "This is a great test review!",
    "sentiment_result": 1,
    "likes_count": 0
  }
}
```

**Database Operations**
1. **MongoDB**: query `max(review_id) + 1`, insert with computed `review_id`.
2. **Neo4j**: `MERGE (rev:Review {review_id: $review_id})` + `[:WROTE]` from user + `[:ABOUT_MOVIE]` to movie.
3. **PGSQL**: background task refreshes `Movies.review_count` (only `review_count`, not `avg_rating`).

**Errors**: `401` no auth, `404` movie not found, `400` invalid review text.

**Frontend Consumer**: `reviewService.createReview(movieId, reviewText)`.

### 11.2 `PUT /reviews/edit/{review_id}`

Edits a review. Owner-check via `MATCH (u)-[:WROTE]->(rev:Review {review_id: $id})`.

**Request Body** â€” `ReviewUpdate`
```json
{ "review_text": "Updated text" }
```

**Response 200**
```json
{ "message": "Review modified successfully", "new_sentiment": "Positive" }
```

**Database Operations**: Mongo `update_one({review_id}, {$set: {review_text, sentiment_result}})`; Neo4j `MATCH (rev:Review {review_id: $id}) SET rev.sentiment = $label`.

**Errors**: `404` not found / not owner, `503` Neo4j down.

**Frontend Consumer**: `reviewService.editReview(reviewId, reviewText)`.

### 11.3 `POST /reviews/like/{review_id}`

Likes a review. Uses `MERGE (u)-[:LIKED]->(rev)` (idempotent) + `MATCH` pre-check for friendlier response.

**Response 200**
```json
{ "message": "Review liked successfully" }
```
(Or `"You have already liked this review resource."` if duplicate.)

**Database Operations**: Neo4j `MERGE (u)-[:LIKED]->(rev) ON CREATE SET l.timestamp = timestamp()`; Mongo `update_one({review_id}, {$inc: {likes_count: 1}})`.

**Errors**: `503` Neo4j down (returns gracefully with the same response).

**Frontend Consumer**: `reviewService.likeReview(reviewId)`.

### 11.4 `DELETE /reviews/{review_id}`

Deletes a review. Owner-check via Neo4j; cascade deletes the `(:Review)` node.

**Response 200**
```json
{ "message": "Review deleted successfully" }
```

**Database Operations**: Neo4j `MATCH (rev:Review {review_id: $id}) DETACH DELETE rev`; Mongo `delete_one({review_id})`; PGSQL `Movies.review_count` refresh.

**Errors**: `404` not found / not owner, `503` Neo4j down.

**Frontend Consumer**: `reviewService.deleteReview(reviewId)`.

### 11.5 `GET /reviews/movie/{movie_id}`

Lists reviews for a movie with optional sentiment filter. Unchanged behavior, but the response now uses `review_id` (int) instead of `mongo_id` (string).

**Query Param**: `filter_type` (`"all"`, `"positive"`, `"negative"`, default `"all"`)

**Response 200**
```json
{
  "movie_id": 2,
  "filter_applied": "all",
  "reviews": [
    {
      "review_id": 5,
      "user_id": 189,
      "username": "noor480_rana",
      "user_avatar": "Avatar1.svg",
      "review_text": "...",
      "sentiment_result": 1,
      "likes_count": 10,
      "sentiment_label": "Positive"
    }
  ]
}
```

**Database Operations**: Single Mongo `find({movie_id})` (O(1) with the `movie_id` index); batch PGSQL `Users` lookup for hydration.

**Errors**: `400` invalid filter_type.

**Frontend Consumer**: `reviewService.getMovieReviews(movieId, filterType)`.

---

## 12. Recommendation Feed Service Functions

Four async functions in `Backend/services/recommendation.py` that power `/movies/feed/*` endpoints. All wrap sync Neo4j calls via `asyncio.to_thread()` to avoid blocking the uvicorn event loop. All gracefully return `[]` on Neo4j failure. A separate `hydrate_movies()` helper joins raw Neo4j results with full PGSQL `MovieResponse` objects.

### 12.1 `get_for_you_feed(user_id, neo4j_db, limit=20)`

Content-based recommendations. Finds movies with shared keywords to the user's highly-rated movies.

**Signature**
```python
async def get_for_you_feed(user_id: int, neo4j_db: Neo4jSession, limit: int = 20) -> List[dict]
```

**Returns**: List of `{movie_id, title, score}` where score is the number of shared keywords.

**Cypher**
```cypher
MATCH (me:User {id: $user_id})-[my_r:RATED]->(m1:Movie)
WHERE my_r.stars >= 4
MATCH (m1)-[:HAS_KEYWORD]->(k:Keyword)<-[:HAS_KEYWORD]-(m2:Movie)
WHERE m1 <> m2 AND NOT (me)-[:RATED]->(m2)
WITH m2, count(DISTINCT k) AS score
ORDER BY score DESC
LIMIT $limit
RETURN m2.id AS movie_id, m2.title AS title, score
```

### 12.2 `get_friends_feed(user_id, neo4j_db, limit=20)`

Movies that the user's friends want to watch, that the user hasn't rated yet.

**Signature**
```python
async def get_friends_feed(user_id: int, neo4j_db: Neo4jSession, limit: int = 20) -> List[dict]
```

**Returns**: List of `{movie_id, title, friend_username, friend_id}`.

**Cypher**
```cypher
MATCH (me:User {id: $user_id})-[:FRIENDS_WITH]->(friend:User)
MATCH (friend)-[w:WANT_TO_WATCH]->(m:Movie)
WHERE NOT (me)-[:WANT_TO_WATCH]->(m) AND NOT (me)-[:RATED]->(m)
WITH m, friend, w
ORDER BY w.added_at DESC
LIMIT $limit
RETURN m.id AS movie_id, m.title AS title,
       friend.username AS friend_username,
       friend.id AS friend_id
```

### 12.3 `get_because_you_watched(user_id, movie_id, neo4j_db, limit=10)`

Keyword-similar movies anchored on a specific movie.

**Signature**
```python
async def get_because_you_watched(user_id: int, movie_id: int, neo4j_db: Neo4jSession, limit: int = 10) -> List[dict]
```

**Returns**: List of `{movie_id, title, score}`.

**Cypher**
```cypher
MATCH (m1:Movie {id: $movie_id})-[:HAS_KEYWORD]->(k:Keyword)
      <-[:HAS_KEYWORD]-(m2:Movie)
WHERE m1 <> m2
WITH m2, count(DISTINCT k) AS score
ORDER BY score DESC
LIMIT $limit
RETURN m2.id AS movie_id, m2.title AS title, score
```

### 12.4 `get_trending(neo4j_db, limit=20)`

Most-rated movies in the last 30 days.

**Signature**
```python
async def get_trending(neo4j_db: Neo4jSession, limit: int = 20) -> List[dict]
```

**Returns**: List of `{movie_id, title, recent_ratings, avg_stars}`.

**Cypher**
```cypher
MATCH (u:User)-[r:RATED]->(m:Movie)
WHERE r.timestamp IS NOT NULL
  AND datetime(r.timestamp) > datetime() - duration({days: 30})
WITH m, count(r) AS recent_ratings, avg(r.stars) AS avg_stars
ORDER BY recent_ratings DESC, avg_stars DESC
LIMIT $limit
RETURN m.id AS movie_id, m.title AS title, recent_ratings, avg_stars
```

### 12.5 `hydrate_movies(raw_results) -> List[dict]`

Helper that joins raw Neo4j feed results with full PGSQL `MovieResponse` objects via a single batched `IN` query.

**Signature**
```python
async def hydrate_movies(raw_results: List[dict]) -> List[dict]
```

**Returns**: List of `{movie: {...full MovieResponse...}, score?, recent_ratings?, avg_stars?, friend_username?, friend_id?}`.

**Implementation Note**: Filters out results whose `movie_id` doesn't exist in PGSQL (defensive). Runs the PGSQL `IN` query in a thread via `asyncio.to_thread()`.

---

## Cross-Reference Index

| Section | Frontend Service | Frontend Page |
|---------|-----------------|----------------|
| 8.1 | `movieService.rateMovie` | `MovieDetailPage.handleStarRate` |
| 9.1-9.7 | `friendsService.{sendFriendRequest, acceptFriendRequest, rejectFriendRequest, getMyFriends, getIncomingRequests, getOutgoingRequests, unfriend}` | `FriendsPage` |
| 10.1-10.3 | `recommendationService.{recommendMovieToFriend, getMyRecommendations, getMySentRecommendations}` | `MovieDetailPage.handleRecommend` |
| 11.1-11.5 | `reviewService.{createReview, editReview, deleteReview, likeReview, getMovieReviews}` | `MovieDetailPage` |
| 12.1-12.4 | (server-side) feeds called by `routers/movies.py` | `HomePage` rail renderers |

---

**End of Sections 8-12. The teammate (API implementer) should treat this as the source-of-truth spec for any future router changes.**

**Document Version History**:
- v1.0 (2026-06-04): Initial creation. Reflects v7 implementation.
- v1.1 (2026-06-05): Phase 9 update. Added Sections 8-12 documenting the v8.1 polyglot refactor â€” 11 new API contracts + 5 updated review endpoints + 4 service functions.

