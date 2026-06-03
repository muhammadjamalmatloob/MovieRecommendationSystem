# seed_all.ps1 — Runs all 3 seeders in the correct order.
# Usage: pwsh -ExecutionPolicy Bypass -File seed_all.ps1
# Requires: venv activated (pip install -r requirements.txt)

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Split-Path -Parent $ScriptDir
$DatasetDir = Join-Path (Split-Path -Parent $BackendDir) "dataset"

$env:MOVIES_CSV = Join-Path $DatasetDir "movies_metadata.csv"
$env:CREDITS_CSV = Join-Path $DatasetDir "credits.csv"
$env:KEYWORDS_CSV = Join-Path $DatasetDir "keywords.csv"
$env:REVIEWS_CSV = Join-Path $DatasetDir "reviews_with_metadata.csv"

$PythonExe = Join-Path $BackendDir "venv" "Scripts" "python.exe"

Write-Host "=== Phase 5.2 Seed Execution ==="
Write-Host ""

Write-Host "Step 1/3: Neo4j Catalog + Social Graph..."
& $PythonExe (Join-Path $ScriptDir "neo4j_seed.py")
if ($LASTEXITCODE -ne 0) { Write-Host "FAILED"; exit 1 }

Write-Host "Step 2/3: MongoDB Review Text..."
& $PythonExe (Join-Path $ScriptDir "mongodb_seed.py")
if ($LASTEXITCODE -ne 0) { Write-Host "FAILED"; exit 1 }

Write-Host "Step 3/3: Neo4j Review Linker (mongo_id bridge)..."
& $PythonExe (Join-Path $ScriptDir "neo4j_review_linker.py")
if ($LASTEXITCODE -ne 0) { Write-Host "FAILED"; exit 1 }

Write-Host ""
Write-Host "=== All seeders completed successfully ==="
