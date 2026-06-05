#!/bin/bash
# seed_all.sh — Orchestrates all 5 seeders in strict relational order
# Usage: chmod +x seed_all.sh && ./seed_all.sh
# Requires: venv activated (pip install -r requirements.txt)

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$(dirname "$SCRIPT_DIR")"
DATASET_DIR="$(dirname "$BACKEND_DIR")/dataset"

export MOVIES_CSV="$DATASET_DIR/movies_metadata.csv"
export CREDITS_CSV="$DATASET_DIR/credits.csv"
export KEYWORDS_CSV="$DATASET_DIR/keywords.csv"
export REVIEWS_CSV="$DATASET_DIR/reviews_with_metadata.csv"
export USERS_CSV="$DATASET_DIR/users_record.csv"

PYTHON_EXE="$BACKEND_DIR/venv/bin/python"

echo "=== Phase 9 Unified Seeding Pipeline ==="
echo ""

echo "Step 1/5: PostgreSQL Movies & Genres Seeding..."
"$PYTHON_EXE" "$SCRIPT_DIR/pgsql_movie_seed.py"

echo "Step 2/5: PostgreSQL Users Seeding..."
"$PYTHON_EXE" "$SCRIPT_DIR/pgsql_user_seed.py"

echo "Step 3/5: MongoDB Reviews Seeding..."
"$PYTHON_EXE" "$SCRIPT_DIR/mongodb_seed.py"

echo "Step 4/5: Neo4j Catalog + Social Graph Seeding..."
"$PYTHON_EXE" "$SCRIPT_DIR/neo4j_seed.py"

echo "Step 5/5: Neo4j Review Linker (mongo_id bridge)..."
"$PYTHON_EXE" "$SCRIPT_DIR/neo4j_review_linker.py"

echo ""
echo "=== All 5 seeders completed successfully! ==="
