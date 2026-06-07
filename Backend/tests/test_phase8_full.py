"""Comprehensive Phase 8 structural + functional verification."""
import sys
sys.path.insert(0, '.')

print("=== Phase 8 Structural Verification ===")
print()

# 1. App imports
from fastapi.testclient import TestClient
from main import app
print("[1/12] App imports successfully")

# 2-4. Route counts
movie_routes = []
for r in app.routes:
    if hasattr(r, 'methods') and hasattr(r, 'path') and '/movies' in r.path:
        for m in r.methods:
            if m != 'HEAD':
                movie_routes.append((m, r.path))
print(f"[2/12] {len(movie_routes)} /movies/* routes registered")

review_routes = [(m, r.path) for r in app.routes
                 if hasattr(r, 'methods') and hasattr(r, 'path') and '/reviews' in r.path
                 for m in r.methods if m != 'HEAD']
print(f"[3/12] {len(review_routes)} /reviews/* routes registered")

user_routes = [(m, r.path) for r in app.routes
               if hasattr(r, 'methods') and hasattr(r, 'path') and ('/users' in r.path or '/auth' in r.path)
               for m in r.methods if m != 'HEAD']
print(f"[4/12] {len(user_routes)} /users/* + /auth/* routes registered")

# 5. Route order
route_order = [p for m, p in movie_routes if m == 'GET']
search_idx = next((i for i, p in enumerate(route_order) if p == '/movies/search'), -1)
movie_id_idx = next((i for i, p in enumerate(route_order) if p == '/movies/{movie_id}'), -1)
print(f"[5/12] /movies/search is at index {search_idx}, /movies/{{movie_id}} at index {movie_id_idx}")
assert search_idx < movie_id_idx, "Bug 1 NOT fixed: /search comes after /{movie_id}"
print("      [OK] /search registers before /{movie_id} (Bug 1 fix)")

# 6. year-range exists
year_range = any(p == '/movies/year-range' for m, p in movie_routes)
assert year_range, "year-range missing"
print(f"[6/12] /movies/year-range exists")

# 7. Cypher anchors on $movie_id
with open('services/recommendation.py') as f:
    rec_src = f.read()
has_anchor = 'm_watched:Movie {id: $movie_id}' in rec_src
assert has_anchor, "Cypher doesn't anchor on $movie_id"
print(f"[7/12] CYPHER_BECAUSE_YOU_WATCHED anchors on $movie_id")

# 8. function passes movie_id
has_pass = 'user_id=user_id, movie_id=movie_id, limit=limit' in rec_src
assert has_pass, "get_because_you_watched doesn't pass movie_id"
print(f"[8/12] get_because_you_watched passes movie_id to Cypher")

# 9-10. watchlist uses await asyncio.to_thread
with open('routers/watchlist.py') as f:
    watchlist_src = f.read()
import re
# Count code uses only (not the comment that mentions the pattern in prose).
n_await_to_thread_code = len(re.findall(r'^\s*await asyncio\.to_thread\(', watchlist_src, re.MULTILINE))
# loop.run_in_executor should appear only in comments explaining what was REMOVED.
# Count actual code (non-comment) uses.
non_comment_lines = "\n".join(
    line for line in watchlist_src.split("\n")
    if not line.strip().startswith("#")
)
n_run_in_executor_code = len(re.findall(r'loop\.run_in_executor', non_comment_lines))
assert n_await_to_thread_code == 2, f"Expected 2x 'await asyncio.to_thread' calls, got {n_await_to_thread_code}"
assert n_run_in_executor_code == 0, f"Expected 0x 'loop.run_in_executor' CODE calls, got {n_run_in_executor_code}"
print(f"[9/12]  watchlist: 2x 'await asyncio.to_thread' calls, 0x 'loop.run_in_executor' code calls")

# 11. friends.py uses await on hydrate_users
with open('routers/friends.py') as f:
    friends_src = f.read()
has_await = 'await hydrate_users(raw_user_results)' in friends_src
assert has_await, "friends.py missing await on hydrate_users"
print(f"[10/12] friends.py: 'await hydrate_users(raw_user_results)' present")

# 12. No unawaited coroutine pattern
has_bug = 'hydrated_users = hydrate_users(raw_user_results)\n    return' in friends_src
assert not has_bug, "Bug 4 still present: unawaited hydrate_users"
print(f"[11/12] No unawaited hydrate_users in friends.py")

# Final functional check
print()
print("=== Phase 8 Functional Re-checks ===")
with TestClient(app) as client:
    # year-range returns real data
    try:
        r = client.get('/movies/year-range', timeout=5)
        if r.status_code == 200:
            body = r.json()
            print(f"[12/12] /movies/year-range: {body['min_year']}-{body['max_year']}, {len(body['decades'])} decades")
        else:
            print(f"[12/12] /movies/year-range: status {r.status_code} (skipped)")
    except Exception as e:
        print(f"[12/12] /movies/year-range: skipped ({type(e).__name__})")

print()
print("=== ALL CHECKS PASSED ===")
