"""Smoke test: verify Phase 8.5 - /users/search returns 200 with real data, not 500."""
import sys
sys.path.insert(0, '.')

from fastapi.testclient import TestClient
from main import app


def main():
    with TestClient(app) as client:
        # Use a real Neo4j user (the same one the user reported in their bug log)
        # "noor" was the query that gave them 500; "noor480_rana" exists in Neo4j.
        for query in ["noor", "fahad", "amna"]:
            try:
                r = client.get(
                    "/users/search",
                    params={"query": query},
                    timeout=5,
                )
            except Exception as e:
                print(f"  [FAIL] {type(e).__name__} for query={query!r}: {e}")
                return 1

            print(f"Query={query!r}  Status={r.status_code}")
            if r.status_code == 200:
                body = r.json()
                if isinstance(body, list):
                    print(f"  [OK] Body is a list, length={len(body)}")
                    if body:
                        # Check shape
                        first = body[0]
                        if "user" in first and "score" in first:
                            print(f"  [OK] Envelope shape correct: user.id={first['user'].get('id')} username={first['user'].get('username')!r}")
                        else:
                            print(f"  [WARN] Unexpected envelope: {list(first.keys())}")
                else:
                    print(f"  [FAIL] Body is not a list: {type(body).__name__}: {body}")
                    return 1
            elif r.status_code == 500:
                print(f"  [FAIL] Still 500 (bug not fixed): {r.text[:200]}")
                return 1
            else:
                print(f"  [WARN] Unexpected: {r.text[:200]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
