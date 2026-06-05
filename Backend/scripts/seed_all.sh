#!/bin/bash
# seed_all.sh — Orchestrates all 12 seeders in strict dependency order.
# Usage: chmod +x seed_all.sh && ./seed_all.sh
# Requires: Python 3.10+ (uses PEP 604 unions) and venv at Backend/venv/
#
# Pipeline order is critical: downstream seeders depend on upstream node/edge IDs.
#   Phase 1 (PGSQL Foundation): movies, genres, movie-genres, users
#   Phase 2 (PGSQL Derived):    watchlists
#   Phase 3 (MongoDB):           reviews
#   Phase 4 (Neo4j):            movies, genres, edges, users, friends, reviews,
#                                ratings, likes, watchlist mirror
#   Phase 5 (Redis):            watchlist cache
#
# All 12 seeders are idempotent: re-running produces the same end state.

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$(dirname "$SCRIPT_DIR")"
DATASET_DIR="$(dirname "$BACKEND_DIR")/dataset"

export MOVIES_UPDATED_CSV="$DATASET_DIR/movies_updated.csv"
export GENRES_CSV="$DATASET_DIR/genres.csv"
export MOVIE_GENRES_CSV="$DATASET_DIR/movie-genres.csv"
export USERS_CSV="$DATASET_DIR/users.csv"
export RATINGS_CSV="$DATASET_DIR/ratings.csv"
export REVIEWS_CSV_UPDATED="$DATASET_DIR/reviews_with_metadata_updated.csv"
export REVIEW_LIKES_CSV="$DATASET_DIR/review_likes_dummy.csv"
export USER_FRIENDS_CSV="$DATASET_DIR/user_friends.csv"
export USER_FRIEND_REQUESTS_CSV="$DATASET_DIR/user_friend_requests.csv"
export USER_RECOMMENDATIONS_CSV="$DATASET_DIR/user_recommendations.csv"
export KEYWORDS_CSV="$DATASET_DIR/keywords.csv"
export CREDITS_CSV="$DATASET_DIR/credits.csv"

if [ -x "$BACKEND_DIR/venv/bin/python" ]; then
    PYTHON_EXE="$BACKEND_DIR/venv/bin/python"
elif command -v python3 >/dev/null 2>&1; then
    PYTHON_EXE="$(command -v python3)"
else
    PYTHON_EXE="$(command -v python)"
fi

echo "=== Polyglot Movie Recommendation System — 12-Step Seed Pipeline ==="
echo "Backend : $BACKEND_DIR"
echo "Dataset : $DATASET_DIR"
echo "Python  : $PYTHON_EXE"
echo ""

run_step() {
    local label="$1"
    local script="$2"
    echo "[Step $label] $script"
    "$PYTHON_EXE" "$SCRIPT_DIR/$script"
}

echo "=== Phase 1: PGSQL Foundation ==="
run_step "1.1/12" pgsql_movie_seed.py
run_step "1.2/12" pgsql_genre_seed.py
run_step "1.3/12" pgsql_movie_genre_seed.py
run_step "1.4/12" pgsql_user_seed.py

echo ""
echo "=== Phase 2: PGSQL Derived ==="
run_step "2/12"    pgsql_watchlist_seed.py

echo ""
echo "=== Phase 3: MongoDB ==="
run_step "3/12"    mongodb_seed.py

echo ""
echo "=== Phase 4: Neo4j ==="
run_step "4.1/12"  neo4j_seed.py
run_step "4.2/12"  neo4j_review_linker.py
run_step "4.3/12"  neo4j_rating_seed.py
run_step "4.4/12"  neo4j_likes_seed.py
run_step "4.5/12"  neo4j_watchlist_mirror.py
run_step "4.6/12"  neo4j_friend_request_seed.py
run_step "4.7/12"  neo4j_recommendation_seed.py

echo ""
echo "=== Phase 5: Redis ==="
run_step "5/12"    redis_watchlist_seed.py

echo ""
echo "=== All 12 seeders completed successfully! ==="
