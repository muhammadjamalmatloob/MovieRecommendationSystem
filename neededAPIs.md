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
| **Status** | ⏳ Pending Hand-off |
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
| **Status** | ⏳ Pending Hand-off |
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
**CRITICAL REFACTOR**: Retrieves reviews for a movie using fast, direct MongoDB indexing instead of sequential Neo4j lookups followed by N MongoDB queries.

### Current Bottleneck
The current implementation (v7) executes the following inefficient pattern:
1. Query Neo4j: Find all `Review` nodes with `ABOUT_MOVIE` relationship to the target movie.
2. Extract `mongo_id` values from the Neo4j result.
3. **Loop N times** (where N = number of reviews): Execute `mongo_coll.find_one({"_id": ObjectId(mongo_id)})` for each review.

**This causes O(N) database round-trips** and fails if Neo4j is unavailable, even though the data is entirely in MongoDB.

### Corrected Design (v8)
MongoDB review documents now store `user_id` and `movie_id` directly. A single indexed query retrieves all reviews: `mongo_coll.find({"movie_id": movie_id})`.

### API Details
| Aspect | Value |
|--------|-------|
| **Status** | 🔄 In Refactor |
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

### Database Operations (MongoDB-Centric)
1. **Single indexed query**: `mongo_coll.find({"movie_id": movie_id})`
2. **Apply sentiment filter** (if `filter_type != "all"`).
3. **Populate user details** (username, avatar) by cross-referencing PostgreSQL `users` table on `user_id`.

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
    "detail": "Invalid filter_type. Must be 'all', 'positive', or 'negative'."
  }
  ```
- `404 Not Found`: Movie not found in the catalog.
  ```json
  {
    "detail": "Movie not found."
  }
  ```

### Frontend Consumer
- **Hook**: `useMovies.js` (if fetching on homepage feed) or direct call in `MovieDetailPage.jsx`.
- **Component**: `MovieDetailPage.jsx` → Reviews section.

### Performance Expectations
- **Previous (v7)**: O(N) database round-trips. For 100 reviews, ~100ms latency.
- **New (v8)**: O(1) single indexed MongoDB query. For 100 reviews, ~5-10ms latency.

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

| Endpoint | Method | Status | Database(s) | Responsibility |
|----------|--------|--------|-------------|-----------------|
| `/auth/` | POST | ✅ Implemented | PostgreSQL | Signup (existing) |
| `/auth/token` | POST | ✅ Implemented | PostgreSQL | Login (existing) |
| `/users/me` | GET | ✅ Implemented | PostgreSQL, Neo4j | Get current user (existing) |
| **`/users/me`** | **PATCH** | **⏳ Pending** | **PostgreSQL** | **Update profile + avatar string** |
| **`/users/me/password`** | **PATCH** | **⏳ Pending** | **PostgreSQL** | **Update password hash** |
| `/users/me/watchlist/` | POST | ✅ Implemented | PostgreSQL, Neo4j, Redis | Add to watchlist (existing) |
| `/users/me/watchlist/{movie_id}` | DELETE | ✅ Implemented | PostgreSQL, Neo4j, Redis | Remove from watchlist (existing) |
| `/users/me/watchlist/check/{movie_id}` | GET | ✅ Implemented | Redis (primary), PostgreSQL (fallback) | O(1) watchlist check (existing) |
| **`/reviews/movie/{movie_id}`** | **GET** | **🔄 Refactor** | **MongoDB** | **Direct indexed lookup (optimize for v8)** |
| `/reviews/create` | POST | ✅ Implemented | MongoDB, Neo4j, PostgreSQL | Create review (existing) |

---

## 10. Implementation Handoff Checklist

### For Backend Developer (Your Teammate)
- [ ] Implement `PATCH /users/me` accepting `first_name`, `second_name`, `email`, `profile` (validate avatar names).
- [ ] Implement `PATCH /users/me/password` with current password verification and bcrypt hashing.
- [ ] Refactor `GET /reviews/movie/{movie_id}` to query MongoDB directly with indexed lookups.
- [ ] Create `Backend/scripts/pgsql_user_seed.py` to seed users from CSV with bcrypt password hashing and random avatar assignment.
- [ ] Update `mongodb_seed.py` to include `user_id` and `movie_id` in review documents.
- [ ] Create MongoDB indexes on `movie_id` and `user_id` fields.

### For Frontend Developer (Your Responsibility)
- [ ] Remove raw file upload logic from `ProfilePage.jsx`.
- [ ] Build beautiful avatar picker grid displaying all 56 predefined SVGs.
- [ ] Update `useUserProfile.js` to handle `profile` string in `saveAccount()`.
- [ ] Update `authService.js` to remove `uploadAvatar()` multipart logic.
- [ ] Verify `vite build` compiles with 0 errors.

### For Database Manager (Your Responsibility)
- [ ] Verify MongoDB schema changes and index creation.
- [ ] Run unified seeding `seed_all.sh` and validate data consistency.
- [ ] Smoke-test O(1) watchlist checks with Redis.
- [ ] Audit all database constraints and relationships.

---

**Document Version History**:
- v1.0 (2026-06-04): Initial creation. Reflects string-reference avatar design, MongoDB optimization, and multi-database synchronization patterns.
