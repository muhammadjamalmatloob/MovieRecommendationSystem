# seed_all.ps1 — Orchestrates all 5 seeders in strict relational order
# Usage: pwsh -ExecutionPolicy Bypass -File seed_all.ps1
# Requires: venv activated (pip install -r requirements.txt)

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Split-Path -Parent $ScriptDir
$DatasetDir = Join-Path (Split-Path -Parent $BackendDir) "dataset"

$env:MOVIES_CSV = Join-Path $DatasetDir "movies_metadata.csv"
$env:CREDITS_CSV = Join-Path $DatasetDir "credits.csv"
$env:KEYWORDS_CSV = Join-Path $DatasetDir "keywords.csv"
$env:REVIEWS_CSV = Join-Path $DatasetDir "reviews_with_metadata.csv"
$env:USERS_CSV = Join-Path $DatasetDir "users_record.csv"

$PythonExe = Join-Path $BackendDir "venv" "Scripts" "python.exe"

Write-Host "=== Phase 9 Unified Seeding Pipeline ==="
Write-Host ""

Write-Host "Step 1/5: PostgreSQL Movies & Genres Seeding..."
& $PythonExe (Join-Path $ScriptDir "pgsql_movie_seed.py")
if ($LASTEXITCODE -ne 0) { Write-Host "FAILED at Step 1"; exit 1 }

Write-Host "Step 2/5: PostgreSQL Users Seeding..."
& $PythonExe (Join-Path $ScriptDir "pgsql_user_seed.py")
if ($LASTEXITCODE -ne 0) { Write-Host "FAILED at Step 2"; exit 1 }

Write-Host "Step 3/5: MongoDB Reviews Seeding..."
& $PythonExe (Join-Path $ScriptDir "mongodb_seed.py")
if ($LASTEXITCODE -ne 0) { Write-Host "FAILED at Step 3"; exit 1 }

Write-Host "Step 4/5: Neo4j Catalog + Social Graph Seeding..."
& $PythonExe (Join-Path $ScriptDir "neo4j_seed.py")
if ($LASTEXITCODE -ne 0) { Write-Host "FAILED at Step 4"; exit 1 }

Write-Host "Step 5/5: Neo4j Review Linker (mongo_id bridge)..."
& $PythonExe (Join-Path $ScriptDir "neo4j_review_linker.py")
if ($LASTEXITCODE -ne 0) { Write-Host "FAILED at Step 5"; exit 1 }

Write-Host ""
Write-Host "=== All 5 seeders completed successfully! ==="
